# D:\indian_railway_project\accounts\forms.py

from django import forms
from django.contrib.auth.forms import AuthenticationForm, UserCreationForm
from .models import User # Import your custom User model
# Removed: from .models import Station, CoachType # <-- THIS LINE IS REMOVED

# Update the UserRegisterForm to remove phone_number
class UserRegisterForm(UserCreationForm):
    email = forms.EmailField(required=True, help_text='Required. Enter a valid email address.')

    class Meta(UserCreationForm.Meta):
        model = User
        fields = UserCreationForm.Meta.fields + ('email',)

    def clean_email(self):
        email = self.cleaned_data['email']
        if User.objects.filter(email=email).exists():
            raise forms.ValidationError("This email address is already registered.")
        return email

    def save(self, commit=True):
        user = super().save(commit=False)
        user.email = self.cleaned_data['email']
        
        user.is_active = False 
        user.is_email_verified = False

        if commit:
            user.save()
        return user

class UserLoginForm(AuthenticationForm):
    pass

class OTPForm(forms.Form):
    otp_code = forms.CharField(
        max_length=6,
        min_length=6,
        widget=forms.TextInput(attrs={'placeholder': 'Enter 6-digit OTP'}),
        help_text='Enter the OTP sent to your email.', # Updated help text
        error_messages={'required': 'Please enter the OTP.', 'min_length': 'OTP must be 6 digits.', 'max_length': 'OTP must be 6 digits.'}
    )

    def clean_otp_code(self):
        otp_code = self.cleaned_data['otp_code']
        if not otp_code.isdigit():
            raise forms.ValidationError("OTP must contain only digits.")
        return otp_code

