# D:\indian_railway_project\accounts\admin.py

from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from .models import User, OTP

@admin.register(User)
class CustomUserAdmin(UserAdmin):
    list_display = (
        'username', 
        'email', 
        'is_active', 
        'is_staff', 
        'is_email_verified'
    )
    
    # Redefine fieldsets to explicitly include 'is_email_verified' without duplicating 'email'
    # UserAdmin.fieldsets already includes 'email' in the 'Personal info' section.
    # We will add 'is_email_verified' to a new or existing section.
    fieldsets = (
        (None, {'fields': ('username', 'password')}),
        (('Personal info'), {'fields': ('first_name', 'last_name', 'email')}), # email is already here
        (('Permissions'), {
            'fields': ('is_active', 'is_staff', 'is_superuser', 'groups', 'user_permissions'),
        }),
        (('Important dates'), {'fields': ('last_login', 'date_joined')}),
        (('OTP Verification'), {'fields': ('is_email_verified',)}), # NEW SECTION for email verification status
    )
    
    # Redefine add_fieldsets for user creation to include 'is_email_verified'
    # For user creation, 'is_email_verified' would typically start as False, so it can be omitted
    # from the creation form if desired, or included if you want to manually set it.
    # For a registration flow, it should always start False. Let's keep it simple.
    add_fieldsets = UserAdmin.add_fieldsets + (
        (('Verification Status'), {'fields': ('is_email_verified',)}),
    )

    list_filter = UserAdmin.list_filter + ('is_active', 'is_email_verified',)
    search_fields = ('username', 'email',)


@admin.register(OTP)
class OTPAdmin(admin.ModelAdmin):
    list_display = ('user', 'otp_code', 'channel', 'created_at', 'expires_at', 'is_verified')
    list_filter = ('channel', 'is_verified', 'created_at', 'expires_at')
    search_fields = ('user__username', 'user__email', 'otp_code')
    readonly_fields = ('user', 'otp_code', 'created_at', 'expires_at')

