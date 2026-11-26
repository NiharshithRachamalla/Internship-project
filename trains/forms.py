# D:\indian_railway_project\trains\forms.py

from django import forms
from .models import Station, CoachType
from datetime import date 
from django.forms import formset_factory # Import formset_factory

class TrainSearchForm(forms.Form):
    source_station = forms.CharField(
        label='From Station',
        max_length=100,
        widget=forms.TextInput(attrs={'placeholder': 'Enter Source Station'})
    )
    destination_station = forms.CharField(
        label='To Station',
        max_length=100,
        widget=forms.TextInput(attrs={'placeholder': 'Enter Destination Station'})
    )
    journey_date = forms.DateField(
        label='Journey Date',
        widget=forms.DateInput(attrs={'type': 'date'}),
        input_formats=['%Y-%m-%d']
    )

    def clean(self):
        cleaned_data = super().clean()
        source = cleaned_data.get('source_station')
        destination = cleaned_data.get('destination_station')
        journey_date = cleaned_data.get('journey_date')

        if source is not None and ('(' not in source or ')' not in source):
            raise forms.ValidationError("Please select a valid source station from the suggestions (e.g., 'Station Name (CODE)').")
        
        if destination is not None and ('(' not in destination or ')' not in destination):
            raise forms.ValidationError("Please select a valid destination station from the suggestions (e.g., 'Station Name (CODE)').")

        if source and destination and source == destination:
            raise forms.ValidationError("Source and Destination stations cannot be the same.")
        
        if journey_date and journey_date < date.today():
            raise forms.ValidationError("Journey date cannot be in the past.")
        
        return cleaned_data

class PassengerForm(forms.Form):
    GENDER_CHOICES = [
        ('M', 'Male'),
        ('F', 'Female'),
        ('O', 'Other'),
    ]

    name = forms.CharField( 
        label='Passenger Name',
        max_length=100,
        widget=forms.TextInput(attrs={'placeholder': 'Full Name'}),
        error_messages={'required': 'Please enter the passenger\'s name.'}
    )
    age = forms.IntegerField( 
        label='Age',
        min_value=0,
        max_value=120,
        widget=forms.NumberInput(attrs={'placeholder': 'Age', 'min': 0, 'max': 120}),
        error_messages={
            'required': 'Please enter the passenger\'s age.',
            'min_value': 'Age cannot be negative.',
            'max_value': 'Age seems too high.'
        }
    )
    gender = forms.ChoiceField( 
        label='Gender',
        choices=GENDER_CHOICES,
        widget=forms.RadioSelect, 
        error_messages={'required': 'Please select the passenger\'s gender.'}
    )

class BookingForm(forms.Form):
    total_passengers = forms.IntegerField(
        label='Number of Passengers',
        min_value=1,
        max_value=6, 
        initial=1,
        widget=forms.NumberInput(attrs={'class': 'form-control', 'min': 1, 'max': 6}),
        error_messages={'required': 'Please enter the number of passengers.',
                        'min_value': 'At least one passenger is required.',
                        'max_value': 'Maximum 6 passengers per booking.'}
    )
    coach_type = forms.ChoiceField(label='Select Coach Type', choices=[])

    def __init__(self, *args, **kwargs):
        coach_type_choices = kwargs.pop('coach_type_choices', [])
        super().__init__(*args, **kwargs)
        self.fields['coach_type'].choices = coach_type_choices
        self.fields['coach_type'].widget = forms.Select(attrs={
            # REMOVED CLASS: 'form-select', # Remove this to test bare HTML select
            'aria-label': 'Select Coach Type'
        })
        self.fields['coach_type'].error_messages = {'required': 'Please select a coach type.'}

    def clean_coach_type(self):
        coach_type_code = self.cleaned_data['coach_type'] 
        return coach_type_code

PassengerFormSet = formset_factory(PassengerForm, extra=1, can_delete=False)
