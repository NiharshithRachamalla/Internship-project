# D:\indian_railway_project\accounts\views.py

from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import login, logout, authenticate
from django.contrib import messages
from django.contrib.auth.forms import AuthenticationForm 
from django.contrib.auth.decorators import login_required
from .forms import UserRegisterForm, OTPForm 
from .models import User, OTP 
from trains.models import Ticket, BookingTransaction # Import BookingTransaction
from django.core.mail import send_mail 
from django.conf import settings 
from django.utils import timezone 
import random 
import logging 

logger = logging.getLogger(__name__)

def generate_and_send_otp(user):
    """Generates a 6-digit OTP and sends it to the user's email."""
    otp_code = ''.join(random.choices('0123456789', k=6))
    
    # Set OTP to expire in 5 minutes
    expires_at = timezone.now() + timezone.timedelta(minutes=5)
    
    # Invalidate any previous unverified OTPs for this user and channel
    OTP.objects.filter(user=user, is_verified=False, channel='email').update(is_verified=True, expires_at=timezone.now()) # Mark old OTPs as expired/used
    
    # Create the new OTP
    OTP.objects.create(user=user, otp_code=otp_code, expires_at=expires_at, channel='email')

    # Send email
    subject = 'Your OTP for Account Verification'
    message = f'Hi {user.username},\n\nYour One-Time Password (OTP) is: {otp_code}\n\nThis OTP is valid for 5 minutes. Do not share it with anyone.\n\nThanks,\nIndian Railway Project Team'
    from_email = settings.EMAIL_HOST_USER
    recipient_list = [user.email]

    try:
        send_mail(subject, message, from_email, recipient_list, fail_silently=False)
        logger.info(f"OTP sent to {user.email}")
        return True
    except Exception as e:
        logger.error(f"Failed to send OTP email to {user.email}: {e}")
        return False

def register_view(request):
    if request.method == 'POST':
        form = UserRegisterForm(request.POST) 
        if form.is_valid():
            user = form.save() 
            
            if generate_and_send_otp(user):
                messages.success(request, "Account created successfully! An OTP has been sent to your email for verification. Please check your inbox (and spam folder).")
                return redirect('accounts:verify_otp', user_id=user.id)
            else:
                user.delete() 
                messages.error(request, "Account created, but failed to send verification email. Please try again or contact support.")
                logger.error(f"Account for {user.username} created but OTP email failed to send. User deleted.")
                return render(request, 'accounts/register.html', {'form': form})
        else:
            messages.error(request, "Registration failed. Please correct the errors below.")
            logger.error(f"Registration form errors: {form.errors.as_json()}") 
    else:
        form = UserRegisterForm() 
    return render(request, 'accounts/register.html', {'form': form})

def login_view(request):
    if request.method == 'POST':
        form = AuthenticationForm(request, data=request.POST)
        if form.is_valid():
            username = form.cleaned_data.get('username')
            password = form.cleaned_data.get('password')
            user = authenticate(request, username=username, password=password) 
            if user is not None:
                if user.is_active and user.is_email_verified: 
                    login(request, user)
                    messages.info(request, f"Welcome, {username}! You are now logged in.")
                    return redirect('trains:home')
                elif not user.is_active or not user.is_email_verified: 
                    messages.warning(request, "Your account is not fully verified. Please verify your email to log in.")
                    return redirect('accounts:verify_otp', user_id=user.id) 
            else:
                messages.error(request, "Invalid username or password.")
        else:
            messages.error(request, "Invalid username or password.")
    else:
        form = AuthenticationForm()
    return render(request, 'accounts/login.html', {'form': form})

@login_required
def logout_view(request):
    logout(request)
    messages.info(request, "You have been logged out.")
    return redirect('accounts:login')

@login_required
def my_bookings(request):
    # CHANGED: Retrieve BookingTransaction objects for the current user
    # Use select_related('user') to optimize fetching the user for display
    # Use prefetch_related('tickets') to optimize fetching all related tickets for each transaction
    booking_transactions = BookingTransaction.objects.filter(user=request.user).order_by('-booking_date').prefetch_related('tickets')
    return render(request, 'accounts/my_bookings.html', {'booking_transactions': booking_transactions})

def verify_otp_view(request, user_id):
    user = get_object_or_404(User, id=user_id)

    if user.is_active and user.is_email_verified:
        messages.info(request, "Your account is already verified. You can log in.")
        return redirect('accounts:login')

    if request.method == 'POST':
        form = OTPForm(request.POST)
        if form.is_valid():
            otp_code = form.cleaned_data['otp_code']
            
            otp_obj = OTP.objects.filter(
                user=user, 
                otp_code=otp_code, 
                is_verified=False,
                expires_at__gt=timezone.now(),
                channel='email'
            ).order_by('-created_at').first()

            if otp_obj:
                otp_obj.is_verified = True
                otp_obj.save()

                user.is_email_verified = True
                user.is_active = True 
                user.save()

                messages.success(request, "Email successfully verified! You can now log in.")
                return redirect('accounts:login')
            else:
                messages.error(request, "Invalid or expired OTP. Please try again.")
                form = OTPForm() 
        else: 
            messages.error(request, "Please enter a valid 6-digit OTP.")
            logger.error(f"OTP form errors: {form.errors.as_json()}")
            
    else: 
        form = OTPForm() 

    context = {
        'form': form,
        'user_id': user.id,
        'username': user.username,
        'email': user.email
    }
    return render(request, 'accounts/verify_otp.html', context)

def resend_otp_view(request, user_id):
    user = get_object_or_404(User, id=user_id)
    if user.is_active and user.is_email_verified:
        messages.info(request, "Your account is already verified.")
        return redirect('accounts:login')

    OTP.objects.filter(user=user, is_verified=False, expires_at__gt=timezone.now(), channel='email').delete()

    if generate_and_send_otp(user):
        messages.success(request, "A new OTP has been sent to your email.")
    else:
        messages.error(request, "Failed to resend OTP. Please try again.")
    
    return redirect('accounts:verify_otp', user_id=user.id)
