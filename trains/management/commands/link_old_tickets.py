# D:\indian_railway_project\trains\management\commands\link_old_tickets.py

from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.conf import settings
from django.utils import timezone
import random
import string
from decimal import Decimal

# Import your models
from trains.models import Ticket, BookingTransaction
from accounts.models import User # Assuming your custom User model is here

# Helper function to generate a random PNR, consistent with your models.py
def generate_pnr_for_command():
    return ''.join(random.choices(string.digits, k=10))

class Command(BaseCommand):
    help = 'Links existing Ticket records without a BookingTransaction to new BookingTransaction records.'

    def handle(self, *args, **options):
        self.stdout.write(self.style.SUCCESS('Starting to link old Ticket records to BookingTransactions...'))

        try:
            # Ensure at least one user exists to link new BookingTransactions to.
            # This is critical if old tickets have no associated user data.
            first_user = User.objects.first()
            if not first_user:
                raise CommandError(
                    "No users found in the database. Cannot create BookingTransactions for old tickets. "
                    "Please create at least one user (e.g., superuser) before running this command."
                )

            # Filter for tickets where booking_transaction is currently NULL
            # Use .select_for_update() if this operation might conflict with concurrent writes
            # but for a one-off command, it's usually not strictly needed unless a very busy system.
            unlinked_tickets = Ticket.objects.filter(booking_transaction__isnull=True)
            
            if not unlinked_tickets.exists():
                self.stdout.write(self.style.WARNING('No unlinked Ticket records found. Database already clean.'))
                return

            total_linked = 0
            with transaction.atomic(): # Ensure atomicity of the operation
                for ticket in unlinked_tickets:
                    # Create a new BookingTransaction for each unlinked Ticket
                    # Assign to the first user found
                    # Generate a new PNR, use current time for booking_date, and ticket's fare
                    booking_transaction_instance = BookingTransaction.objects.create(
                        user=first_user,
                        pnr=generate_pnr_for_command(),
                        booking_date=timezone.now(),
                        total_fare=ticket.fare, # Use the individual ticket's fare
                        is_cancelled=False # Assume old unlinked tickets are not cancelled
                    )
                    ticket.booking_transaction = booking_transaction_instance
                    ticket.save(update_fields=['booking_transaction']) # Save only the FK field
                    total_linked += 1

            self.stdout.write(self.style.SUCCESS(f'Successfully linked {total_linked} old Ticket records to new BookingTransactions.'))

        except Exception as e:
            raise CommandError(f'An error occurred during linking: {e}')

