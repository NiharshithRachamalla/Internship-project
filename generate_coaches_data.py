print("--- DEBUG: Script execution started (generate_coaches_data.py) ---")
import os
import django
import csv
import random

# Set up Django environment
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'railway_reservation.settings')
django.setup()

from trains.models import Train, CoachType

# --- Configuration ---
# Output CSV file path for generated coaches
OUTPUT_CSV_FILE_PATH = 'generated_coaches.csv'

# Define typical coach counts for different coach types
# These are ranges (min, max) for number of coaches of that type per train
COACH_DISTRIBUTION = {
    '1A': (1, 2),   # AC First Class
    '2A': (2, 3),   # AC 2-Tier
    '3A': (3, 5),   # AC 3-Tier
    'SL': (5, 10),  # Sleeper Class
    'GEN_UNRESERVED': (2, 4), # Renamed key to match full name
    'CC': (1, 3),   # AC Chair Car
    '2S': (3, 6),   # Second Seating
    'FC': (1, 2),   # First Class
    'EC': (1, 2),   # Executive Chair Car
}
# Map from your CoachType names (as they appear in DB/CSV) to the simplified keys used in COACH_DISTRIBUTION
COACH_NAME_MAPPING = {
    'AC First Class': '1A',
    'AC 2 Tier': '2A',
    'AC 3 Tier': '3A',
    'Sleeper Class': 'SL',
    'General Unreserved': 'GEN_UNRESERVED', # CORRECTED: Match the full name
    'Executive Chair Car': 'EC',
    'AC Chair Car': 'CC',
    'First Class': 'FC',
    'Second Seating': '2S',
}
# --- End Configuration ---

def generate_coach_data_csv():
    """
    Generates a CSV file containing coach information for all trains.
    Assigns a random number of coaches of each type to each train.
    """
    print(f"Starting generation of coach data to {OUTPUT_CSV_FILE_PATH}...")
    
    # Define CSV headers for the output file
    csv_headers = [
        'train_number',
        'coach_type_name',
        'coach_number'
    ]

    coaches_generated_count = 0
    coaches_skipped_count = 0

    try:
        with open(OUTPUT_CSV_FILE_PATH, mode='w', newline='', encoding='utf-8') as file:
            writer = csv.writer(file)
            writer.writerow(csv_headers) # Write the header row

            # Fetch all trains and coach types
            all_trains = Train.objects.all().order_by('number')
            coach_types_db = {ct.name: ct for ct in CoachType.objects.all()} # Map name to object for easy lookup
            
            # Map coach types from DB to our distribution keys
            coach_type_to_distribution_key = {}
            for db_name, db_obj in coach_types_db.items():
                if db_name in COACH_NAME_MAPPING:
                    coach_type_to_distribution_key[db_obj] = COACH_NAME_MAPPING[db_name]
                else:
                    print(f"Warning: CoachType '{db_name}' not found in COACH_NAME_MAPPING. This coach type will not be assigned to trains during generation.")
                    # coaches_skipped_count += 1 # Not a skip of a coach, but a type that won't be generated

            total_trains = all_trains.count()
            print(f"Processing coaches for {total_trains} trains...")

            for train_index, train in enumerate(all_trains):
                coach_index_counter = 1 # Used for numbering coaches sequentially (e.g., A1, A2, B1, B2)

                # Iterate through defined coach distributions
                for db_coach_type_obj, dist_key in coach_type_to_distribution_key.items():
                    if dist_key in COACH_DISTRIBUTION:
                        min_count, max_count = COACH_DISTRIBUTION[dist_key]
                        num_coaches = random.randint(min_count, max_count)

                        for i in range(num_coaches):
                            # Determine prefix for coach number based on type for common naming conventions
                            prefix = ""
                            if db_coach_type_obj.name == "AC First Class":
                                prefix = "H"
                            elif db_coach_type_obj.name == "AC 2 Tier":
                                prefix = "A"
                            elif db_coach_type_obj.name == "AC 3 Tier":
                                prefix = "B"
                            elif db_coach_type_obj.name == "Sleeper Class":
                                prefix = "S"
                            elif db_coach_type_obj.name == "General Unreserved": # CORRECTED: Match the full name
                                prefix = "GS"
                            elif db_coach_type_obj.name == "AC Chair Car":
                                prefix = "C"
                            elif db_coach_type_obj.name == "Executive Chair Car":
                                prefix = "EC" # Specific prefix for Executive Chair Car
                            elif db_coach_type_obj.name == "First Class":
                                prefix = "F"
                            elif db_coach_type_obj.name == "Second Seating":
                                prefix = "D"

                            coach_number = f"{prefix}{i+1}" if prefix else f"C{coach_index_counter}" # Fallback if no specific prefix
                            
                            writer.writerow([
                                train.number,
                                db_coach_type_obj.name, # Use the full name from DB, now correctly "General Unreserved"
                                coach_number
                            ])
                            coaches_generated_count += 1
                            coach_index_counter += 1 # Increment for next generic coach number if prefix not used

                    # else: # Removed this print as it's handled by the warning above
                    #     print(f"Warning: No distribution defined for coach type key '{dist_key}'. Skipping coaches for this type on Train {train.number}.")
                    #     coaches_skipped_count += 1 

                if (train_index + 1) % 100 == 0:
                    print(f"Processed {train_index + 1}/{total_trains} trains for coaches...")

        print(f"\nCoach data generation complete.")
        print(f"Total Coaches generated: {coaches_generated_count}")
        print(f"Total Coach Types skipped in generation (no distribution): {coaches_skipped_count}") # This counts types not in COACH_DISTRIBUTION
        print(f"Generated CSV file: {OUTPUT_CSV_FILE_PATH}")

    except FileNotFoundError:
        print(f"Error: Could not create the output CSV file at '{OUTPUT_CSV_FILE_PATH}'. Check permissions or path.")
    except Exception as e:
        print(f"An unexpected error occurred during coach data generation: {e}")

if __name__ == '__main__':
    generate_coach_data_csv()