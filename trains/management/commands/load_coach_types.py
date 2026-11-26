# railway_reservation/trains/management/commands/load_coach_types.py
import csv
from django.core.management.base import BaseCommand, CommandError
from trains.models import CoachType # Import your CoachType model

class Command(BaseCommand):
    help = 'Loads coach type data from a CSV file into the database.'

    def add_arguments(self, parser):
        parser.add_argument('csv_file', type=str, help='The path to the coach types CSV file')

    def handle(self, *args, **options):
        csv_file_path = options['csv_file']
        self.stdout.write(self.style.SUCCESS(f'Attempting to load coach types from: {csv_file_path}'))

        try:
            with open(csv_file_path, newline='', encoding='utf-8') as csvfile:
                reader = csv.DictReader(csvfile)

                # --- ADDED DEBUG PRINT STATEMENT ---
                self.stdout.write(self.style.NOTICE(f'CSV Headers found by DictReader: {reader.fieldnames}'))

                required_headers = ['name', 'capacity', 'base_fare_multiplier']
                if not all(header in reader.fieldnames for header in required_headers):
                    raise CommandError(f"CSV file must contain all required headers: {', '.join(required_headers)}. Detected: {reader.fieldnames}")

                created_count = 0
                updated_count = 0

                for row_num, row in enumerate(reader, start=1):
                    # --- ADDED DEBUG PRINT STATEMENT FOR EACH ROW (Optional, uncomment if needed) ---
                    # self.stdout.write(self.style.SQL_COLTYPE(f"Processing row {row_num}: {row}"))
                    # --- END DEBUG PRINT STATEMENT ---

                    try:
                        # Use .get() with a default empty string to prevent NoneType errors
                        coach_type_name = row.get('name', '').strip()
                        capacity_str = row.get('capacity', '').strip()
                        base_fare_multiplier_str = row.get('base_fare_multiplier', '').strip()

                        if not coach_type_name:
                            self.stdout.write(self.style.WARNING(f'Skipping row {row_num} due to missing name: {row}'))
                            continue
                        if not capacity_str:
                            self.stdout.write(self.style.WARNING(f'Skipping row {row_num} due to missing capacity: {row}'))
                            continue
                        if not base_fare_multiplier_str:
                            self.stdout.write(self.style.WARNING(f'Skipping row {row_num} due to missing base_fare_multiplier: {row}'))
                            continue

                        capacity = int(capacity_str)
                        base_fare_multiplier = float(base_fare_multiplier_str)

                        coach_type, created = CoachType.objects.update_or_create(
                            name=coach_type_name,
                            defaults={
                                'capacity': capacity,
                                'base_fare_multiplier': base_fare_multiplier
                            }
                        )
                        if created:
                            created_count += 1
                            self.stdout.write(self.style.SUCCESS(f'Created CoachType: {coach_type.name}'))
                        else:
                            updated_count += 1
                            self.stdout.write(self.style.MIGRATE_HEADING(f'Updated CoachType: {coach_type.name}'))

                    except (ValueError, KeyError, TypeError) as e:
                        self.stdout.write(self.style.ERROR(f"Error processing row {row_num} ({row}): {e}"))
                        continue

            self.stdout.write(self.style.SUCCESS(f'Successfully loaded coach type data!'))
            self.stdout.write(self.style.SUCCESS(f'Created: {created_count} coach types'))
            self.stdout.write(self.style.SUCCESS(f'Updated: {updated_count} coach types'))

        except FileNotFoundError:
            raise CommandError(f'CSV file not found at: {csv_file_path}')
        except Exception as e:
            # Re-raise the exception with a more descriptive message if it's the NoneType error
            if "argument of type 'NoneType' is not iterable" in str(e):
                raise CommandError(f"Error loading coach types: Data issue in CSV. Please ensure headers ({', '.join(required_headers)}) are exact and rows are well-formed. Raw error: {e}")
            else:
                raise CommandError(f'Error loading coach types: {e}')