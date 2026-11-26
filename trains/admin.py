# D:\indian_railway_project\trains\admin.py

from django.contrib import admin
# Import the new BookingTransaction model
from .models import Station, TrainType, Route, Train, TrainStop, CoachType, Coach, Seat, BookingTransaction, Ticket

# Admin for Station
@admin.register(Station)
class StationAdmin(admin.ModelAdmin):
    list_display = ('name', 'code', 'city', 'state')
    search_fields = ('name', 'code', 'city', 'state')
    list_filter = ('state',)

# Admin for TrainType
@admin.register(TrainType)
class TrainTypeAdmin(admin.ModelAdmin):
    list_display = ('name',)
    search_fields = ('name',)

# Admin for Route (if you're using it - currently not directly linked to booking)
@admin.register(Route)
class RouteAdmin(admin.ModelAdmin):
    list_display = ('name',)
    search_fields = ('name',)

# Inline for TrainStop to manage stops directly from the Train admin
class TrainStopInline(admin.TabularInline):
    model = TrainStop
    extra = 1 # Number of empty forms to display
    fields = ('station', 'arrival_time', 'departure_time', 'order', 'distance', 'day')
    # raw_id_fields = ('station',) # Optional: if you have too many stations

# Inline for Coach to manage coaches directly from the Train admin
class CoachInline(admin.TabularInline):
    model = Coach
    extra = 1
    fields = ('coach_type', 'coach_number', 'capacity')
    raw_id_fields = ('coach_type',) # Link to coach_type

# Admin for Train
@admin.register(Train)
class TrainAdmin(admin.ModelAdmin):
    list_display = ('name', 'number', 'train_type', 'runs_daily')
    search_fields = ('name', 'number')
    list_filter = ('train_type', 'runs_daily')
    inlines = [TrainStopInline, CoachInline]

# Admin for TrainStop (if not using inline only)
# @admin.register(TrainStop)
# class TrainStopAdmin(admin.ModelAdmin):
#     list_display = ('train', 'station', 'arrival_time', 'departure_time', 'order', 'distance', 'day')
#     list_filter = ('train', 'station', 'day')
#     search_fields = ('train__name', 'station__name')
#     raw_id_fields = ('train', 'station')

# Admin for CoachType
@admin.register(CoachType)
class CoachTypeAdmin(admin.ModelAdmin):
    list_display = ('name', 'code', 'capacity', 'base_fare_multiplier')
    search_fields = ('name', 'code')

# Admin for Coach (if not using inline only)
# @admin.register(Coach)
# class CoachAdmin(admin.ModelAdmin):
#     list_display = ('train', 'coach_type', 'coach_number', 'capacity')
#     list_filter = ('train', 'coach_type')
#     search_fields = ('train__name', 'coach_number')
#     raw_id_fields = ('train', 'coach_type')

# Admin for Seat
@admin.register(Seat)
class SeatAdmin(admin.ModelAdmin):
    list_display = ('coach', 'seat_number', 'is_booked')
    list_filter = ('coach__train', 'coach__coach_type', 'is_booked')
    search_fields = ('coach__train__number', 'coach__coach_number', 'seat_number')
    raw_id_fields = ('coach',)

# NEW INLINE: TicketInline for BookingTransactionAdmin
class TicketInline(admin.TabularInline):
    model = Ticket
    extra = 0 # No empty forms by default
    fields = (
        'passenger_name', 'passenger_age', 'passenger_gender',
        'train', 'journey_date', 'source_station', 'destination_station',
        'coach_type', 'coach', 'seat', 'fare'
    )
    raw_id_fields = ('train', 'source_station', 'destination_station', 'coach_type', 'coach', 'seat')
    readonly_fields = ('fare',) # Fare should be calculated, not edited manually
    
# NEW ADMIN: BookingTransactionAdmin
@admin.register(BookingTransaction)
class BookingTransactionAdmin(admin.ModelAdmin):
    list_display = ('pnr', 'user', 'booking_date', 'total_fare', 'is_cancelled')
    list_filter = ('is_cancelled', 'booking_date', 'user')
    search_fields = ('pnr', 'user__username', 'user__email')
    inlines = [TicketInline]
    # raw_id_fields = ('user',) # If you have many users
    readonly_fields = ('booking_date', 'total_fare', 'cancellation_date') # These fields are set automatically

    def get_queryset(self, request):
        # Prefetch related tickets to avoid N+1 queries when displaying inlines
        return super().get_queryset(request).prefetch_related('tickets')


# MODIFIED ADMIN: TicketAdmin
# No longer registering Ticket directly if it's primarily managed via BookingTransactionInline.
# However, if you want to keep a standalone Ticket admin for direct access:
@admin.register(Ticket)
class TicketAdmin(admin.ModelAdmin):
    # Updated list_display to access fields via booking_transaction
    list_display = (
        'booking_transaction_pnr', 'booking_transaction_user', 'passenger_name', 
        'train', 'journey_date', 'coach_type', 'coach', 'seat', 
        'fare', 'booking_transaction_status'
    )
    # Updated list_filter to access fields via booking_transaction
    list_filter = (
        'journey_date', 'coach_type', 'coach__train', 
        'booking_transaction__is_cancelled', 'booking_transaction__booking_date',
        'passenger_gender'
    )
    search_fields = (
        'booking_transaction__pnr', 'booking_transaction__user__username', 
        'passenger_name', 'train__number', 'seat__seat_number'
    )
    raw_id_fields = ('booking_transaction', 'train', 'source_station', 'destination_station', 'coach_type', 'coach', 'seat')
    
    # Custom methods to display fields from BookingTransaction
    @admin.display(description='PNR')
    def booking_transaction_pnr(self, obj):
        return obj.booking_transaction.pnr
    
    @admin.display(description='User')
    def booking_transaction_user(self, obj):
        return obj.booking_transaction.user.username

    @admin.display(description='Booking Status')
    def booking_transaction_status(self, obj):
        return "Cancelled" if obj.booking_transaction.is_cancelled else "Confirmed"
    
    def get_queryset(self, request):
        # Optimize queryset to fetch related BookingTransaction
        return super().get_queryset(request).select_related('booking_transaction', 'booking_transaction__user')
