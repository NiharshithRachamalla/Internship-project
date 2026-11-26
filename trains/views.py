# D:\indian_railway_project\trains\views.py

from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db.models import Q
from django.http import JsonResponse
from datetime import date, timedelta, datetime 
import random
import string
from django.db import transaction, IntegrityError # Import IntegrityError
from django.utils import timezone 
from decimal import Decimal 
from django.core.mail import send_mail 
from django.conf import settings 
from django.urls import reverse 

from .forms import TrainSearchForm, PassengerFormSet, BookingForm 
from .models import Station, Train, Coach, Ticket, CoachType, TrainStop, Seat, BookingTransaction 

# Define base price & min fare as Decimal for accurate calculations
DEFAULT_FARE_PER_KM = Decimal('2.0') 
MIN_FARE = Decimal('100.0') 

# PNR generation function (now specifically for BookingTransaction)
def generate_pnr():
    return ''.join(random.choices(string.digits, k=10))

def home(request):
    return render(request, 'trains/home.html')

def train_search(request):
    form = TrainSearchForm(request.GET or None)
    trains = []
    if form.is_valid():
        source_station_str = form.cleaned_data['source_station']
        destination_station_str = form.cleaned_data['destination_station']
        journey_date = form.cleaned_data['journey_date']

        source_code = source_station_str.split('(')[-1].replace(')', '').strip()
        destination_code = destination_station_str.split('(')[-1].replace(')', '').strip()

        try:
            source_station = Station.objects.get(code=source_code)
            destination_station = Station.objects.get(code=destination_code)
        except Station.DoesNotExist:
            messages.error(request, "Invalid source or destination station selected. Please use the autocomplete suggestions.")
            return render(request, 'trains/train_search.html', {'form': form, 'trains': []})

        possible_trains = Train.objects.filter(
            stops__station=source_station
        ).filter(
            stops__station=destination_station
        ).distinct()
        
        for train in possible_trains:
            source_stop = train.stops.filter(station=source_station).order_by('order').first()
            destination_stop = train.stops.filter(station=destination_station).order_by('order').first()

            if source_stop and destination_stop and source_stop.order < destination_stop.order:
                runs_on_date = False
                if train.runs_daily:
                    runs_on_date = True
                else:
                    if source_stop.day and source_stop.day == journey_date.isoweekday():
                        runs_on_date = True
                
                if runs_on_date:
                    start_dist = Decimal(str(source_stop.distance)) if source_stop.distance is not None else Decimal('0.0')
                    end_dist = Decimal(str(destination_stop.distance)) if destination_stop.distance is not None else Decimal('0.0')
                    
                    calculated_distance = end_dist - start_dist
                    train_distance = max(Decimal('1.0'), calculated_distance) 

                    train_data = {
                        'train': train,
                        'source_station': source_station,
                        'destination_station': destination_station,
                        'journey_date': journey_date,
                        'coaches': [], 
                        'duration': 'N/A', 
                        'arrival_time': destination_stop.arrival_time,
                        'departure_time': source_stop.departure_time,
                        'arrival_day': (journey_date + timedelta(days=destination_stop.day - source_stop.day)).strftime('%a'), 
                        'distance': train_distance 
                    }
                    
                    coaches_by_type = {}
                    all_physical_coaches_on_train = Coach.objects.filter(train=train).select_related('coach_type')

                    for physical_coach_instance in all_physical_coaches_on_train:
                        coach_type_obj = physical_coach_instance.coach_type
                        
                        # Total booked seats for a specific coach instance on this journey date
                        booked_seats_for_this_instance = Ticket.objects.filter(
                            train=train,
                            coach=physical_coach_instance, 
                            journey_date=journey_date,
                            booking_transaction__is_cancelled=False # Consider only non-cancelled bookings
                        ).count()
                        
                        available_seats_for_this_instance = physical_coach_instance.capacity - booked_seats_for_this_instance
                        available_seats_for_this_instance = max(0, available_seats_for_this_instance)

                        if coach_type_obj.code not in coaches_by_type:
                            fare_calculated = Decimal(str(coach_type_obj.base_fare_multiplier)) * train_distance * DEFAULT_FARE_PER_KM
                            coaches_by_type[coach_type_obj.code] = {
                                'name': coach_type_obj.name,
                                'code': coach_type_obj.code,
                                'total_capacity': 0,
                                'total_available_seats': 0,
                                'fare': fare_calculated 
                            }
                        
                        coaches_by_type[coach_type_obj.code]['total_capacity'] += physical_coach_instance.capacity
                        coaches_by_type[coach_type_obj.code]['total_available_seats'] += available_seats_for_this_instance
                    
                    for coach_code, aggregated_data in coaches_by_type.items():
                        final_fare = max(MIN_FARE, aggregated_data['fare']).quantize(Decimal('0.01'))
                        train_data['coaches'].append({
                            'name': aggregated_data['name'],
                            'code': aggregated_data['code'],
                            'available_seats': aggregated_data['total_available_seats'], 
                            'fare': final_fare
                        })
                    trains.append(train_data)
    elif request.GET:
        messages.warning(request, "Please ensure all fields are correctly filled, especially station names from suggestions.")
        import logging
        logger = logging.getLogger(__name__)
        logger.warning(f"DEBUG: Train search form errors: {form.errors.as_ul()}")

    return render(request, 'trains/train_search.html', {'form': form, 'trains': trains})

def get_station_suggestions(request):
    term = request.GET.get('term', '')
    if term:
        stations = Station.objects.filter(
            Q(name__icontains=term) | Q(code__icontains=term)
        ).values('name', 'code')[:10]
        suggestions = [{"label": f"{s['name']} ({s['code']})", "value": f"{s['name']} ({s['code']})"} for s in stations]
        return JsonResponse(suggestions, safe=False)
    return JsonResponse([], safe=False)

@login_required
@transaction.atomic # Ensure all operations within this view are part of a single transaction
def book_ticket(request, train_id, journey_date, source_id, destination_id):
    train = get_object_or_404(Train, id=train_id)
    source_station = get_object_or_404(Station, id=source_id)
    destination_station = get_object_or_404(Station, id=destination_id)
    journey_date_obj = date.fromisoformat(journey_date)

    source_stop = train.stops.filter(station=source_station).order_by('order').first()
    destination_stop = train.stops.filter(station=destination_station).order_by('order').first()
    
    start_dist = Decimal(str(source_stop.distance)) if source_stop and source_stop.distance is not None else Decimal('0.0')
    end_dist = Decimal(str(destination_stop.distance)) if destination_stop and destination_stop.distance is not None else Decimal('0.0')
    
    calculated_distance = end_dist - start_dist
    train_distance = max(Decimal('1.0'), calculated_distance) 

    coaches_for_display_aggregated = []
    all_physical_coaches_on_train = Coach.objects.filter(train=train).select_related('coach_type')
    coaches_by_type_map = {}

    for physical_coach_instance in all_physical_coaches_on_train:
        coach_type_obj = physical_coach_instance.coach_type

        # Calculate booked seats for this specific physical coach instance
        booked_seats_for_this_instance = Ticket.objects.filter(
            train=train,
            coach=physical_coach_instance, 
            journey_date=journey_date_obj,
            booking_transaction__is_cancelled=False # Only count non-cancelled tickets
        ).count()
        
        available_seats_for_this_instance = physical_coach_instance.capacity - booked_seats_for_this_instance
        available_seats_for_this_instance = max(0, available_seats_for_this_instance)

        if coach_type_obj.code not in coaches_by_type_map:
            fare_calculated = Decimal(str(coach_type_obj.base_fare_multiplier)) * train_distance * DEFAULT_FARE_PER_KM
            coaches_by_type_map[coach_type_obj.code] = {
                'name': coach_type_obj.name,
                'code': coach_type_obj.code,
                'total_capacity': 0,
                'total_available_seats': 0,
                'fare': fare_calculated 
            }
        coaches_by_type_map[coach_type_obj.code]['total_capacity'] += physical_coach_instance.capacity
        coaches_by_type_map[coach_type_obj.code]['total_available_seats'] += available_seats_for_this_instance
    
    for coach_code, aggregated_data in coaches_by_type_map.items():
        final_fare = max(MIN_FARE, aggregated_data['fare']).quantize(Decimal('0.01'))
        coaches_for_display_aggregated.append({
            'name': aggregated_data['name'],
            'code': aggregated_data['code'],
            'available_seats': aggregated_data['total_available_seats'], 
            'fare': final_fare
        })

    available_coach_types_choices = []
    seen_coach_type_codes = set()
    for c in Coach.objects.filter(train=train).select_related('coach_type').order_by('coach_type__code'):
        if c.coach_type and c.coach_type.code not in seen_coach_type_codes:
            available_coach_types_choices.append((c.coach_type.code, f"{c.coach_type.name} ({c.coach_type.code})"))
            seen_coach_type_codes.add(c.coach_type.code)
    
    print(f"DEBUG: Dropdown Choices for train {train.number}: {available_coach_types_choices}")


    context = {
        'train': train,
        'source_station': source_station,
        'destination_station': destination_station,
        'journey_date': journey_date_obj,
        'coaches': coaches_for_display_aggregated, 
        'train_distance': train_distance 
    }

    if request.method == 'POST':
        booking_form = BookingForm(request.POST, coach_type_choices=available_coach_types_choices)
        passenger_formset = PassengerFormSet(request.POST, prefix='passengers')

        if booking_form.is_valid():
            total_passengers = booking_form.cleaned_data['total_passengers']
            selected_coach_code = booking_form.cleaned_data['coach_type']
            selected_coach_for_booking = Coach.objects.filter(
                train=train, 
                coach_type__code=selected_coach_code
            ).first() 

            if not selected_coach_for_booking:
                 messages.error(request, "Selected coach type not found for this train. Please try again.")
                 context.update({
                    'booking_form': booking_form,
                    'passenger_formset': passenger_formset, 
                 })
                 return render(request, 'trains/book_ticket.html', context)

            # Recalculate available seats just before booking, inside the atomic block for accuracy
            current_booked_seats = Ticket.objects.filter(
                train=train,
                coach=selected_coach_for_booking, 
                journey_date=journey_date_obj,
                booking_transaction__is_cancelled=False # Only count non-cancelled tickets
            ).count()
            
            remaining_seats = selected_coach_for_booking.capacity - current_booked_seats 
            if total_passengers > remaining_seats:
                messages.error(request, f"Not enough seats available in {selected_coach_for_booking.coach_type.name} ({selected_coach_for_booking.coach_type.code}). Only {remaining_seats} seats remaining.")
                context.update({
                    'booking_form': booking_form,
                    'passenger_formset': passenger_formset, 
                })
                return render(request, 'trains/book_ticket.html', context)

            if passenger_formset.is_valid():
                tickets_to_create = []
                total_booking_fare = Decimal('0.00')
                
                try:
                    # Create BookingTransaction first
                    booking_transaction = BookingTransaction.objects.create(
                        user=request.user,
                        # PNR is auto-generated by the model default
                        # total_fare will be updated after tickets are created
                    )

                    # NEW: Get available seats and lock them using select_for_update()
                    # This prevents race conditions where another transaction might grab the same seat
                    available_seats_for_coach_query = Seat.objects.filter(
                        coach=selected_coach_for_booking,
                        is_booked=False # Only consider truly unbooked seats
                    ).select_for_update() # Lock these seats for the duration of the transaction

                    # Check if enough actual seat objects are available after locking
                    if available_seats_for_coach_query.count() < total_passengers:
                        # If not enough seats, raise an IntegrityError which will trigger rollback
                        raise IntegrityError(f"Not enough physical seats available for booking {total_passengers} passengers.")
                    
                    # Randomly sample from the *locked* available seats
                    selected_seat_objects = random.sample(list(available_seats_for_coach_query), total_passengers)

                    valid_passenger_forms_count = 0
                    for i, form in enumerate(passenger_formset): 
                        if form.cleaned_data: 
                            if valid_passenger_forms_count < total_passengers:
                                passenger_name = form.cleaned_data['name'] 
                                passenger_age = form.cleaned_data['age']   
                                passenger_gender = form.cleaned_data['gender'] 

                                current_seat_object = selected_seat_objects[valid_passenger_forms_count] 
                                
                                fare_for_ticket = Decimal(str(selected_coach_for_booking.coach_type.base_fare_multiplier)) * train_distance * DEFAULT_FARE_PER_KM
                                fare_for_ticket = max(MIN_FARE, fare_for_ticket).quantize(Decimal('0.01'))
                                total_booking_fare += fare_for_ticket # Accumulate total fare

                                tickets_to_create.append(
                                    Ticket(
                                        booking_transaction=booking_transaction, 
                                        train=train,
                                        source_station=source_station,
                                        destination_station=destination_station,
                                        journey_date=journey_date_obj,
                                        coach=selected_coach_for_booking, 
                                        seat=current_seat_object, 
                                        coach_type=selected_coach_for_booking.coach_type, 
                                        passenger_name=passenger_name,
                                        passenger_age=passenger_age,
                                        passenger_gender=passenger_gender,
                                        fare=fare_for_ticket 
                                    )
                                )
                                # Mark the seat as booked *immediately* within the transaction
                                current_seat_object.is_booked = True
                                current_seat_object.save() # Save the seat status change
                                
                                valid_passenger_forms_count += 1
                            else:
                                break 

                    if valid_passenger_forms_count != total_passengers:
                        raise IntegrityError(f"Passenger form count mismatch: Expected {total_passengers}, got {valid_passenger_forms_count}. Booking aborted.")

                    # Bulk create tickets
                    Ticket.objects.bulk_create(tickets_to_create)
                    
                    # Update the total_fare on the BookingTransaction now that tickets are created
                    booking_transaction.total_fare = total_booking_fare
                    booking_transaction.save()

                    # --- Email Sending Logic ---
                    if request.user.email: 
                        try:
                            subject = f"Your Train Ticket Booking Confirmation - PNR: {booking_transaction.pnr}"

                            # --- START DEBUG PRINT ---
                            print(f"DEBUG: request.user object type: {type(request.user)}")
                            print(f"DEBUG: request.user.username: {getattr(request.user, 'username', 'NOT_FOUND')}")
                            print(f"DEBUG: request.user.email: {getattr(request.user, 'email', 'NOT_FOUND')}")
                            print(f"DEBUG: Does request.user have 'full_name' attr? {'full_name' in dir(request.user)}")
                            # --- END DEBUG PRINT ---

                            message_body = (
                                f"Dear {request.user.username},\n\n" # <--- Make sure this is now .username
                                f"Your booking for {train.name} ({train.number}) "
                                f"from {source_station.name} ({source_station.code}) "
                                f"to {destination_station.name} ({destination_station.code}) "
                                f"on {journey_date_obj.strftime('%Y-%m-%d')} "
                                f"has been confirmed.\n\n"
                                f"PNR: {booking_transaction.pnr}\n"
                                f"Total Passengers: {total_passengers}\n"
                                f"Total Fare: ₹{booking_transaction.total_fare:.2f}\n\n"
                                f"Passenger Details:\n"
                            )
                            for ticket in tickets_to_create: 
                                message_body += (
                                    f"- Name: {ticket.passenger_name}, Age: {ticket.passenger_age}, "
                                    f"Gender: {ticket.passenger_gender}, Seat: {ticket.seat.seat_number}, "
                                    f"Coach Type: {ticket.coach_type.name} ({ticket.coach_type.code})\n"
                                )
                            message_body += "\nThank you for booking with us!\nIndian Railway Project Team"

                            from_email = settings.EMAIL_HOST_USER 
                            recipient_list = [request.user.email]

                            send_mail(subject, message_body, from_email, recipient_list, fail_silently=False)
                            messages.success(request, f"Your booking is confirmed! PNR: {booking_transaction.pnr}. A confirmation email has been sent to {request.user.email}.")
                        except Exception as email_e:
                            import logging
                            logger = logging.getLogger(__name__)
                            logger.error(f"Failed to send booking confirmation email to {request.user.email}: {email_e}")
                            messages.warning(request, f"Your booking is confirmed! PNR: {booking_transaction.pnr}. However, there was an issue sending the confirmation email. Please check your email configuration.")
                    else:
                        messages.success(request, f"Your booking is confirmed! PNR: {booking_transaction.pnr}. No email address found for your account to send confirmation.")

                    # Redirect to confirm_booking page, passing the booking_transaction_id
                    return redirect(reverse('trains:confirm_booking', kwargs={'booking_transaction_id': booking_transaction.id}))

                except IntegrityError as e: # Catch specific IntegrityError for database conflicts
                    import logging
                    logger = logging.getLogger(__name__)
                    logger.error(f"IntegrityError during booking for user {request.user.username}: {e}")
                    messages.error(request, f"A database conflict occurred (e.g., seat already taken). Please review available seats and try again. Error: {e}")
                    # The transaction.atomic() decorator will automatically roll back
                    # all operations within the block if an IntegrityError (or any exception) occurs.
                    # So, no manual `booking_transaction.delete()` or seat unmarking is needed here.
                    context.update({
                        'booking_form': booking_form,
                        'passenger_formset': passenger_formset,
                        'error_message': 'A database conflict occurred: ' + str(e)
                    })
                    return render(request, 'trains/book_ticket.html', context)
                except Exception as e: # Catch any other unexpected errors
                    import logging
                    logger = logging.getLogger(__name__)
                    logger.error(f"Unexpected error during multi-passenger booking for user {request.user.username}: {e}", exc_info=True) # exc_info=True to log full traceback
                    messages.error(request, "An unexpected error occurred during booking: " + str(e) + ". Please try again. If the problem persists, contact support.")
                    context.update({
                        'booking_form': booking_form,
                        'passenger_formset': passenger_formset,
                        'error_message': 'An unexpected error occurred during booking: ' + str(e)
                    })
                    return render(request, 'trains/book_ticket.html', context)

            else: # PassengerFormSet is invalid
                messages.error(request, "Please correct the passenger details below.")
                context.update({
                    'booking_form': booking_form,
                    'passenger_formset': passenger_formset 
                })
                return render(request, 'trains/book_ticket.html', context)
        else: # booking_form is invalid
            messages.error(request, "Please correct the booking details (number of passengers, coach type).")
            context.update({
                'booking_form': booking_form,
                'passenger_formset': passenger_formset, 
            })
            return render(request, 'trains/book_ticket.html', context)
    else: # GET request
        booking_form = BookingForm(coach_type_choices=available_coach_types_choices)
        passenger_formset = PassengerFormSet(prefix='passengers') 
        context.update({
            'booking_form': booking_form,
            'passenger_formset': passenger_formset,
        })

    return render(request, 'trains/book_ticket.html', context)

# MODIFIED: confirm_booking now takes booking_transaction_id
@login_required
def confirm_booking(request, booking_transaction_id):
    booking_transaction = get_object_or_404(BookingTransaction, id=booking_transaction_id, user=request.user)
    tickets = booking_transaction.tickets.all().order_by('passenger_name') 
    
    context = {
        'booking_transaction': booking_transaction,
        'tickets': tickets, 
    }
    return render(request, 'trains/confirm_booking.html', context)

# MODIFIED: cancel_ticket now takes booking_transaction_id
@login_required
@transaction.atomic # Ensure cancellation is atomic
def cancel_ticket(request, booking_transaction_id):
    booking_transaction = get_object_or_404(BookingTransaction, id=booking_transaction_id, user=request.user) 
    if request.method == 'POST':
        try:
            booking_transaction.is_cancelled = True 
            booking_transaction.cancellation_date = timezone.now() 
            booking_transaction.save()

            for ticket in booking_transaction.tickets.all():
                if ticket.seat:
                    seat_obj = ticket.seat
                    seat_obj.is_booked = False
                    seat_obj.save()

            messages.success(request, f"Booking with PNR {booking_transaction.pnr} has been cancelled.")
            return redirect('accounts:my_bookings')
        except Exception as e:
            import logging
            logger = logging.getLogger(__name__)
            logger.error(f"Error during booking cancellation for PNR {booking_transaction.pnr}: {e}", exc_info=True)
            messages.error(request, "An error occurred during cancellation. Please try again.")
            return redirect('accounts:my_bookings')
    return render(request, 'trains/cancel_ticket.html', {'booking_transaction': booking_transaction})

# MODIFIED: pnr_status_inquiry to use BookingTransaction
def pnr_status_inquiry(request):
    pnr = None
    booking_transaction = None 
    ticket_details = [] 

    if request.method == 'POST':
        pnr = request.POST.get('pnr_number')
        if pnr:
            try:
                booking_transaction = BookingTransaction.objects.get(pnr=pnr)
                ticket_details = booking_transaction.tickets.all().order_by('passenger_name') 
                messages.success(request, f"PNR Status for {pnr} found.")
            except BookingTransaction.DoesNotExist:
                messages.warning(request, f"No booking found for PNR: {pnr}.")
            except Exception as e:
                messages.error(request, f"An error occurred: {e}")
                import logging
                logger = logging.getLogger(__name__)
                logger.error(f"Error during PNR status inquiry for {pnr}: {e}", exc_info=True)
        else:
            messages.error(request, "Please enter a PNR number.")

    return render(request, 'trains/pnr_status.html', {
        'pnr': pnr, 
        'booking_transaction': booking_transaction,
        'ticket_details': ticket_details 
    })
