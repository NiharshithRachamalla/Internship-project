# railway_reservation/trains/management/commands/load_train_stops.py
import csv
from datetime import datetime, time
from django.core.management.base import BaseCommand, CommandError
from trains.models import Train, Station, TrainStop # Import all necessary models

class Command(BaseCommand):
    help = 'Loads train stop data from a CSV file into the database. Requires Trains and Stations to be loaded.'

    def add_arguments(self, parser):
        parser.add_argument('csv_file', type=str, help='The path to the train stops CSV file')

    def handle(self, *args, **options):
        csv_file_path = options['csv_file']
        self.stdout.write(self.style.SUCCESS(f'Attempting to load train stops from: {csv_file_path}'))

        try:
            with open(csv_file_path, newline='', encoding='utf-8') as csvfile:
                reader = csv.DictReader(csvfile)

                self.stdout.write(self.style.NOTICE(f'CSV Headers found by DictReader: {reader.fieldnames}'))

                required_headers = ['train_number', 'station_code', 'arrival_time', 'departure_time', 'day', 'order']
                if not all(header in reader.fieldnames for header in required_headers):
                    raise CommandError(f"CSV file must contain all required headers: {', '.join(required_headers)}. Detected: {reader.fieldnames}")

                created_count = 0
                updated_count = 0

                for row_num, row in enumerate(reader, start=1):
                    try:
                        train_number = row.get('train_number', '').strip()
                        station_code = row.get('station_code', '').strip()
                        arrival_time_str = row.get('arrival_time', '').strip()
                        departure_time_str = row.get('departure_time', '').strip()
                        day_str = row.get('day', '').strip()
                        order_str = row.get('order', '').strip()

                        # --- Basic Validation ---
                        if not (train_number and station_code and day_str and order_str):
                            self.stdout.write(self.style.WARNING(f'Skipping row {row_num} due to missing essential data: {row}'))
                            continue

                        # --- Look up related Train and Station objects ---
                        try:
                            train = Train.objects.get(number=train_number)
                        except Train.DoesNotExist:
                            self.stdout.write(self.style.WARNING(f'Skipping row {row_num} (Train {train_number} not found): {row}'))
                            continue

                        try:
                            station = Station.objects.get(code=station_code)
                        except Station.DoesNotExist:
                            self.stdout.write(self.style.WARNING(f'Skipping row {row_num} (Station {station_code} not found): {row}'))
                            continue

                        # --- Parse day and order ---
                        try:
                            day = int(day_str)
                            order = int(order_str)
                        except ValueError:
                            self.stdout.write(self.style.ERROR(f'Skipping row {row_num} (Invalid day or order format: "{day_str}", "{order_str}"): {row}'))
                            continue

                        # --- Parse arrival and departure times (Robustly handle HH:MM:SS and HH:MM:SS AM/PM) ---
                        parsed_arrival_time = None
                        if arrival_time_str:
                            if arrival_time_str == '00:00:00':
                                parsed_arrival_time = time(0, 0, 0) # Represent '00:00:00' as midnight time object
                            else:
                                try:
                                    parsed_arrival_time = datetime.strptime(arrival_time_str, '%I:%M:%S %p').time() # Try 12-hour AM/PM
                                except ValueError:
                                    try:
                                        parsed_arrival_time = datetime.strptime(arrival_time_str, '%H:%M:%S').time() # Try 24-hour
                                    except ValueError:
                                        self.stdout.write(self.style.ERROR(
                                            f'Skipping row {row_num} (Invalid arrival_time format: "{arrival_time_str}"). '
                                            f'Expected HH:MM:SS or HH:MM:SS AM/PM: {row}'
                                        ))
                                        continue

                        parsed_departure_time = None
                        if departure_time_str:
                            if departure_time_str == '00:00:00':
                                parsed_departure_time = time(0, 0, 0) # Represent '00:00:00' as midnight time object
                            else:
                                try:
                                    parsed_departure_time = datetime.strptime(departure_time_str, '%I:%M:%S %p').time() # Try 12-hour AM/PM
                                except ValueError:
                                    try:
                                        parsed_departure_time = datetime.strptime(departure_time_str, '%H:%M:%S').time() # Try 24-hour
                                    except ValueError:
                                        self.stdout.write(self.style.ERROR(
                                            f'Skipping row {row_num} (Invalid departure_time format: "{departure_time_str}"). '
                                            f'Expected HH:MM:SS or HH:MM:SS AM/PM: {row}'
                                        ))
                                        continue

                        # --- Create or Update TrainStop ---
                        train_stop, created = TrainStop.objects.update_or_create(
                            train=train,
                            order=order,
                            defaults={
                                'station': station,
                                'arrival_time': parsed_arrival_time,
                                'departure_time': parsed_departure_time,
                                'day': day
                            }
                        )

                        if created:
                            created_count += 1
                            self.stdout.write(self.style.SUCCESS(f'Created TrainStop: {train.number}-{station.code} (Order: {order})'))
                        else:
                            updated_count += 1
                            self.stdout.write(self.style.MIGRATE_HEADING(f'Updated TrainStop: {train.number}-{station.code} (Order: {order})'))

                    except (ValueError, KeyError, TypeError, Train.DoesNotExist, Station.DoesNotExist) as e:
                        # This outer except block catches errors not specifically handled by inner `continue`s
                        self.stdout.write(self.style.ERROR(f"Unhandled error processing row {row_num} ({row}): {e}"))
                        continue

            self.stdout.write(self.style.SUCCESS(f'Successfully loaded train stop data!'))
            self.stdout.write(self.style.SUCCESS(f'Created: {created_count} train stops'))
            self.stdout.write(self.style.SUCCESS(f'Updated: {updated_count} train stops'))

        except FileNotFoundError:
            raise CommandError(f'CSV file not found at: {csv_file_path}')
        except Exception as e:
            if "argument of type 'NoneType' is not iterable" in str(e):
                raise CommandError(f"Error loading train stops: Data issue in CSV. Please ensure headers ({', '.join(required_headers)}) are exact and rows are well-formed. Raw error: {e}")
            else:
                raise CommandError(f'Error loading train stops: {e}')