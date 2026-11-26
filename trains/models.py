# D:\indian_railway_project\trains\models.py

from django.db import models
from django.conf import settings
from django.utils import timezone
import random
import string
from decimal import Decimal

class Station(models.Model):
    name = models.CharField(max_length=100, unique=True)
    code = models.CharField(max_length=10, unique=True)
    city = models.CharField(max_length=100)
    state = models.CharField(max_length=100)

    def __str__(self):
        return f"{self.name} ({self.code})"

class TrainType(models.Model):
    name = models.CharField(max_length=50, unique=True)

    def __str__(self):
        return self.name

class Route(models.Model):
    name = models.CharField(max_length=200, unique=True)

    def __str__(self):
        return self.name

class Train(models.Model):
    name = models.CharField(max_length=200)
    number = models.CharField(max_length=20, unique=True)
    train_type = models.ForeignKey(TrainType, on_delete=models.SET_NULL, null=True, blank=True)
    runs_daily = models.BooleanField(default=False)

    def __str__(self):
        return f"{self.name} ({self.number})"

class TrainStop(models.Model):
    train = models.ForeignKey(Train, on_delete=models.CASCADE, related_name='stops')
    station = models.ForeignKey(Station, on_delete=models.CASCADE)
    arrival_time = models.TimeField(null=True, blank=True)
    departure_time = models.TimeField(null=True, blank=True)
    order = models.IntegerField()
    distance = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    day = models.IntegerField(null=True, blank=True) 

    class Meta:
        unique_together = ('train', 'station', 'day')
        ordering = ['order']

    def __str__(self):
        if self.day:
            days_of_week = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
            day_name = days_of_week[self.day - 1]
            return f"{self.train.number} - {self.station.code} (Day: {day_name}, Order: {self.order})"
        return f"{self.train.number} - {self.station.code} (Order: {self.order})"


class CoachType(models.Model):
    name = models.CharField(max_length=50, unique=True)
    code = models.CharField(max_length=10, unique=True, default='UNK')
    capacity = models.IntegerField(default=0)
    base_fare_multiplier = models.DecimalField(max_digits=5, decimal_places=2, default=1.00)

    def __str__(self):
        return self.name

class Coach(models.Model):
    train = models.ForeignKey(Train, on_delete=models.CASCADE, related_name='coaches')
    coach_type = models.ForeignKey(CoachType, on_delete=models.CASCADE)
    coach_number = models.CharField(max_length=10)
    capacity = models.IntegerField()

    class Meta:
        unique_together = ('train', 'coach_number')
        ordering = ['coach_number']

    def __str__(self):
        return f"{self.train.number} - {self.coach_number} ({self.coach_type.code})"

class Seat(models.Model):
    coach = models.ForeignKey(Coach, on_delete=models.CASCADE, related_name='seats')
    seat_number = models.CharField(max_length=10)
    is_booked = models.BooleanField(default=False)

    class Meta:
        unique_together = ('coach', 'seat_number')
        ordering = ['seat_number']

    def __str__(self):
        return f"{self.coach.train.number}-{self.coach.coach_number}-{self.seat_number}"

def generate_pnr():
    return ''.join(random.choices(string.digits, k=10))

# NEW MODEL: BookingTransaction
class BookingTransaction(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='booking_transactions')
    pnr = models.CharField(max_length=10, unique=True, default=generate_pnr) # PNR is unique for the transaction
    booking_date = models.DateTimeField(auto_now_add=True)
    total_fare = models.DecimalField(max_digits=10, decimal_places=2, default=Decimal('0.00')) # Total fare for all tickets in this booking
    is_cancelled = models.BooleanField(default=False)
    cancellation_date = models.DateTimeField(null=True, blank=True)

    def __str__(self):
        return f"Booking PNR: {self.pnr} by {self.user.username}"

    def get_total_fare(self):
        return sum(ticket.fare for ticket in self.tickets.all()).quantize(Decimal('0.01'))


# MODIFIED MODEL: Ticket (booking_transaction is now non-nullable again)
class Ticket(models.Model):
    booking_transaction = models.ForeignKey(
        BookingTransaction, 
        on_delete=models.CASCADE, 
        related_name='tickets',
        # Removed null=True, blank=True - now defaults to non-nullable
    )
    
    train = models.ForeignKey(Train, on_delete=models.CASCADE)
    source_station = models.ForeignKey(Station, on_delete=models.CASCADE, related_name='tickets_from')
    destination_station = models.ForeignKey(Station, on_delete=models.CASCADE, related_name='tickets_to')
    journey_date = models.DateField()
    
    fare = models.DecimalField(max_digits=10, decimal_places=2) 
    
    passenger_name = models.CharField(max_length=255)
    passenger_age = models.IntegerField()
    passenger_gender = models.CharField(max_length=10, choices=[('Male', 'Male'), ('Female', 'Female'), ('Other', 'Other')])

    coach_type = models.ForeignKey(CoachType, on_delete=models.PROTECT)
    coach = models.ForeignKey(Coach, on_delete=models.PROTECT)
    seat = models.OneToOneField(Seat, on_delete=models.PROTECT)

    def __str__(self):
        pnr_display = self.booking_transaction.pnr if self.booking_transaction else "N/A"
        status = "Cancelled" if self.booking_transaction and self.booking_transaction.is_cancelled else "Confirmed"
        return f"PNR: {pnr_display} - {self.train.number} - {self.source_station.code} to {self.destination_station.code} on {self.journey_date} ({self.passenger_name} - {status})"

