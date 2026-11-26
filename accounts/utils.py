# D:\indian_railway_project\accounts\utils.py

import random
import string
from datetime import timedelta
from django.core.mail import send_mail
from django.conf import settings
from django.utils import timezone
import logging

from .models import OTP, User

# Removed: from twilio.rest import Client 

logger = logging.getLogger(__name__)

def generate_otp(user, channel='email', expiry_minutes=5):
    """
    Generates a 6-digit OTP, saves it to the database, and sets an expiration time.
    """
    otp_code = ''.join(random.choices(string.digits, k=6))
    expires_at = timezone.now() + timedelta(minutes=expiry_minutes)

    # Clear any old unverified OTPs for this user and channel
    OTP.objects.filter(user=user, channel=channel, is_verified=False, expires_at__gt=timezone.now()).delete()

    otp_instance = OTP.objects.create(
        user=user,
        otp_code=otp_code,
        expires_at=expires_at,
        channel=channel
    )
    logger.info(f"Generated OTP {otp_code} for user {user.username} via {channel}. Expires at {expires_at}.")
    return otp_code

def send_otp_email(user, otp_code):
    """
    Sends the OTP to the user's email.
    Uses Django's email backend defined in settings.py.
    """
    subject = 'Your OTP for Railway Reservation Registration'
    message = f'Dear {user.username},\n\nYour One-Time Password (OTP) for registration is: {otp_code}\n\nThis OTP is valid for 5 minutes. Do not share it with anyone.\n\nThank you,\nRailway Reservation Team'
    from_email = settings.DEFAULT_FROM_EMAIL
    recipient_list = [user.email]

    try:
        send_mail(subject, message, from_email, recipient_list, fail_silently=False)
        logger.info(f"OTP email sent to {user.email} for user {user.username}.")
        return True
    except Exception as e:
        logger.error(f"Failed to send OTP email to {user.email} for user {user.username}: {e}")
        return False

# Removed: send_otp_sms function

def verify_otp(user, otp_code, channel='email'):
    """
    Verifies the given OTP against the latest unverified OTP for the user and channel.
    """
    try:
        # Get the most recent unverified OTP for the user and channel
        otp_instance = OTP.objects.filter(
            user=user,
            otp_code=otp_code,
            channel=channel,
            is_verified=False, # Only unverified OTPs can be verified
            expires_at__gt=timezone.now() # OTP must not be expired
        ).order_by('-created_at').first() # Get the latest one if multiple exist

        if otp_instance:
            otp_instance.is_verified = True # Mark this specific OTP as used
            otp_instance.save()
            logger.info(f"OTP {otp_code} successfully verified for user {user.username} via {channel}.")
            return True
        else:
            logger.warning(f"OTP {otp_code} failed verification for user {user.username} via {channel}: Not found, expired, or already verified.")
            return False
    except Exception as e:
        logger.error(f"Error during OTP verification for user {user.username}: {e}")
        return False

