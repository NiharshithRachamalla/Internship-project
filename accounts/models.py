# D:\indian_railway_project\accounts\models.py

from django.db import models
from django.contrib.auth.models import AbstractUser
from django.utils import timezone

class User(AbstractUser):
    # Removed: phone_number = models.CharField(max_length=15, blank=True, null=True, unique=True, ...)
    # Removed: is_phone_verified = models.BooleanField(default=False)
    
    # Keep is_email_verified as we are focusing on email OTP
    is_email_verified = models.BooleanField(default=False)

    class Meta:
        swappable = 'AUTH_USER_MODEL' 

    def __str__(self):
        return self.username

class OTP(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='otps')
    otp_code = models.CharField(max_length=6) # Store the 6-digit OTP
    created_at = models.DateTimeField(auto_now_add=True)
    expires_at = models.DateTimeField() # When the OTP becomes invalid
    is_verified = models.BooleanField(default=False) # To track if this OTP has been successfully used
    # Removed 'phone' choice, now only email for channel. Default to 'email'.
    channel = models.CharField(max_length=10, choices=[('email', 'Email')], default='email') 

    def __str__(self):
        return f"OTP for {self.user.username} - Code: {self.otp_code} ({self.channel})"

    def is_valid(self):
        """Checks if the OTP is still valid (not expired and not already verified)."""
        return not self.is_verified and self.expires_at > timezone.now()

