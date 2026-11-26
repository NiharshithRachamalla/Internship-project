# railway_reservation/trains/management/commands/load_trains.py
import csv
from django.core.management.base import BaseCommand, CommandError
from trains.models import Train # Import your Train model

class Command(BaseCommand):
    help = 'Loads train data from a CSV file into the database.'

    def add_arguments(self, parser):
        parser.add_argument('csv_file', type=str, help='The path to the trains CSV file')

    def handle(self, *args, **options):
        csv_file_path = options['csv_file']
        self.stdout.write(self.style.SUCCESS(f'Attempting to load trains from: {csv_file_path}'))

        try:
            with open(csv_file_path, newline='', encoding='utf-8') as csvfile:
                reader = csv.DictReader(csvfile)

                # --- Debugging: Check detected headers ---
                self.stdout.write(self.style.NOTICE(f'CSV Headers found by DictReader: {reader.fieldnames}'))

                required_headers = ['name', 'number', 'train_type']
                if not all(header in reader.fieldnames for header in required_headers):
                    raise CommandError(f"CSV file must contain all required headers: {', '.join(required_headers)}. Detected: {reader.fieldnames}")

                created_count = 0
                updated_count = 0

                for row_num, row in enumerate(reader, start=1):
                    try:
                        # Use .get() with a default empty string for robustness
                        train_name = row.get('name', '').strip()
                        train_number = row.get('number', '').strip() # Train numbers are critical for linking
                        train_type = row.get('train_type', '').strip()

                        # Basic validation: ensure essential fields are not empty
                        if not train_number:
                            self.stdout.write(self.style.WARNING(f'Skipping row {row_num} due to missing train number: {row}'))
                            continue
                        if not train_name:
                            self.stdout.write(self.style.WARNING(f'Skipping row {row_num} due to missing train name: {row}'))
                            continue

                        # Use update_or_create:
                        # It tries to find a Train by its 'number'.
                        # If found, it updates its 'name' and 'train_type'.
                        # If not found, it creates a new Train.
                        train, created = Train.objects.update_or_create(
                            number=train_number, # Assuming number is unique/primary key for trains
                            defaults={
                                'name': train_name,
                                'train_type': train_type
                            }
                        )
                        if created:
                            created_count += 1
                            self.stdout.write(self.style.SUCCESS(f'Created Train: {train.name} ({train.number})'))
                        else:
                            updated_count += 1
                            self.stdout.write(self.style.MIGRATE_HEADING(f'Updated Train: {train.name} ({train.number})'))

                    except (ValueError, KeyError, TypeError) as e:
                        self.stdout.write(self.style.ERROR(f"Error processing row {row_num} ({row}): {e}"))
                        continue

            self.stdout.write(self.style.SUCCESS(f'Successfully loaded train data!'))
            self.stdout.write(self.style.SUCCESS(f'Created: {created_count} trains'))
            self.stdout.write(self.style.SUCCESS(f'Updated: {updated_count} trains'))

        except FileNotFoundError:
            raise CommandError(f'CSV file not found at: {csv_file_path}')
        except Exception as e:
            # Provide a more specific error message if it's the NoneType issue
            if "argument of type 'NoneType' is not iterable" in str(e):
                raise CommandError(f"Error loading trains: Data issue in CSV. Please ensure headers ({', '.join(required_headers)}) are exact and rows are well-formed. Raw error: {e}")
            else:
                raise CommandError(f'Error loading trains: {e}')