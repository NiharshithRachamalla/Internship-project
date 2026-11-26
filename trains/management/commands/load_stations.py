# railway_reservation/trains/management/commands/load_stations.py

import csv
from django.core.management.base import BaseCommand, CommandError
from trains.models import Station # Import your Station model

class Command(BaseCommand): # <--- Ensure this line is correctly defined and indented
    help = 'Loads station data from a CSV file into the database.'

    def add_arguments(self, parser):
        parser.add_argument('csv_file', type=str, help='The path to the stations CSV file')

    def handle(self, *args, **options):
        csv_file_path = options['csv_file']
        self.stdout.write(self.style.SUCCESS(f'Attempting to load data from: {csv_file_path}'))

        try:
            with open(csv_file_path, newline='', encoding='utf-8') as csvfile:
                reader = csv.DictReader(csvfile)

                # Check if required columns exist
                required_headers = ['name', 'code', 'city', 'state']
                if not all(header in reader.fieldnames for header in required_headers):
                    raise CommandError(f"CSV file must contain all required headers: {', '.join(required_headers)}")

                created_count = 0
                updated_count = 0

                for row in reader:
                    station_code = row['code'].strip()
                    station_name = row['name'].strip()
                    station_city = row['city'].strip()
                    station_state = row['state'].strip()

                    if not station_code:
                        self.stdout.write(self.style.WARNING(f'Skipping row due to missing code: {row}'))
                        continue

                    # Check if station already exists by code (assuming code is unique or primary identifier)
                    station, created = Station.objects.update_or_create(
                        code=station_code,
                        defaults={
                            'name': station_name,
                            'city': station_city,
                            'state': station_state
                        }
                    )
                    if created:
                        created_count += 1
                        self.stdout.write(self.style.SUCCESS(f'Created Station: {station.name} ({station.code})'))
                    else:
                        updated_count += 1
                        self.stdout.write(self.style.MIGRATE_HEADING(f'Updated Station: {station.name} ({station.code})'))

            self.stdout.write(self.style.SUCCESS(f'Successfully loaded station data!'))
            self.stdout.write(self.style.SUCCESS(f'Created: {created_count} stations'))
            self.stdout.write(self.style.SUCCESS(f'Updated: {updated_count} stations'))

        except FileNotFoundError:
            raise CommandError(f'CSV file not found at: {csv_file_path}')
        except Exception as e:
            raise CommandError(f'Error loading stations: {e}')