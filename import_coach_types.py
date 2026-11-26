# D:\indian_railway_project\import_coach_types.py

import os
import django
import csv
from django.db import transaction
from decimal import Decimal, InvalidOperation

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'railway_reservation.settings')
django.setup()

from trains.models import CoachType

def import_coach_types(csv_file_path='coach_types.csv'):
    print("--- DEBUG: Script execution started (import_coach_types.py) ---")
    print(f"Starting import of coach type data from {csv_file_path}...")

    # Clear existing CoachType data to prevent duplicates on re-run
    # This line will now work because the table will have the correct schema after successful migrations.
    CoachType.objects.all().delete()
    print("Existing CoachType data cleared.")

    created_count = 0
    updated_count = 0
    skipped_count = 0

    with open(csv_file_path, mode='r', encoding='utf-8') as file:
        reader = csv.DictReader(file)
        
        # --- Explicitly list columns from your CSV to read ---
        # 'name', 'description', 'capacity', 'base_fare_multiplier'

        for row_num, row in enumerate(reader):
            try:
                coach_type_name = row.get('name', '').strip()
                # 'description' is in CSV but NOT in CoachType model, so it is IGNORED.
                # description = row.get('description', '').strip() # This line is commented out/ignored.

                capacity_str = row.get('capacity', '').strip()
                base_fare_multiplier_str = row.get('base_fare_multiplier', '').strip()
                
                # --- 'code' is in CoachType model but NOT in CSV, so it is GENERATED. ---
                coach_type_code = '' 
                if not coach_type_name:
                    print(f"Skipping row {row_num + 2}: 'name' is missing. Row: {row}")
                    skipped_count += 1
                    continue
                
                # Generate a code from name (e.g., from acronym)
                words = coach_type_name.split()
                if len(words) > 1:
                    coach_type_code = ''.join(word[0] for word in words if word).upper()
                else: # If single word or no discernible acronym
                    coach_type_code = coach_type_name[:3].upper() # Take first 3 letters
                
                if not coach_type_code: # Fallback if generation fails
                    coach_type_code = 'UNK' + str(row_num + 1) # Ensure uniqueness

                # Convert capacity to integer
                try:
                    coach_capacity = int(capacity_str)
                    if coach_capacity < 0: # Ensure capacity is non-negative
                        coach_capacity = 0
                except ValueError:
                    print(f"Warning: Invalid capacity '{capacity_str}' for '{coach_type_name}'. Using default 0. Row: {row}")
                    coach_capacity = 0
                
                # Convert base_fare_multiplier to Decimal
                try:
                    base_fare_multiplier = Decimal(base_fare_multiplier_str)
                    if base_fare_multiplier < Decimal('0.1'): # Prevent very low multipliers
                        base_fare_multiplier = Decimal('0.1')
                except (ValueError, InvalidOperation):
                    print(f"Warning: Invalid base_fare_multiplier '{base_fare_multiplier_str}' for '{coach_type_name}'. Using default 1.00. Row: {row}")
                    base_fare_multiplier = Decimal('1.00')

                coach_type, created = CoachType.objects.update_or_create(
                    name=coach_type_name,
                    defaults={
                        'code': coach_type_code, # Generated code
                        'capacity': coach_capacity, # Read from CSV
                        'base_fare_multiplier': base_fare_multiplier # Read from CSV
                    }
                )

                if created:
                    created_count += 1
                    print(f"  Created CoachType: '{coach_type.name}' (Code: {coach_type.code}, Capacity: {coach_type.capacity}, Multiplier: {coach_type.base_fare_multiplier})")
                else:
                    updated_count += 1
                    print(f"  Updated CoachType: '{coach_type.name}' (Code: {coach_type.code}, Capacity: {coach_type.capacity}, Multiplier: {coach_type.base_fare_multiplier})")

            except KeyError as e:
                skipped_count += 1
                print(f"Error: Missing expected CSV column for row {row_num + 2}: {e}. Skipping row. Row content: {row}")
            except Exception as e:
                skipped_count += 1
                print(f"An unexpected error occurred while processing row {row_num + 2}: {row} - Error: {e}")
                
    print("\nCoach Type import complete.")
    print(f"Total Coach Types created: {created_count}")
    print(f"Total Coach Types updated: {updated_count}")
    print(f"Total Coach Types skipped: {skipped_count}")
    print(f"Current total Coach Types in DB: {CoachType.objects.count()}")

if __name__ == '__main__':
    import_coach_types('coach_types.csv')

