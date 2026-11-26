print("--- DEBUG: Script execution started (import_coaches.py) ---")
import os
import django
import csv

# Set up Django environment
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'railway_reservation.settings')
django.setup()

from trains.models import Train, CoachType, Coach # Import Coach model

# --- Configuration ---
# Path to the generated coaches CSV file
CSV_FILE_PATH = 'generated_coaches.csv' # <--- This is the file you are preparing

# Adjust column headers to match your generated_coaches.csv exactly
CSV_HEADERS = {
    'train_number': 'train_number',
    'coach_type_name': 'coach_type_name', # Name of the CoachType
    'coach_number': 'coach_number',
}
# --- End Configuration ---

def import_coach_data():
    """
    Imports coach data from the specified CSV_FILE_PATH into the Django Coach model.
    """
    print(f"Starting import of coach data from {CSV_FILE_PATH}...")
    try:
        with open(CSV_FILE_PATH, mode='r', encoding='utf-8') as file:
            reader = csv.DictReader(file)
            coaches_created_count = 0
            coaches_updated_count = 0
            coaches_skipped_count = 0

            # --- Initial checks on CSV headers ---
            if not reader.fieldnames:
                print(f"ERROR: The CSV file '{CSV_FILE_PATH}' appears to be empty or has no header row. Skipping import.")
                return

            missing_headers = [h for h in CSV_HEADERS.values() if h not in reader.fieldnames]
            if missing_headers:
                print(f"ERROR: Missing required headers in CSV file '{CSV_FILE_PATH}': {', '.join(missing_headers)}. Please check your CSV column names and ensure they match the script's CSV_HEADERS config.")
                return


            # Iterate through each row in the CSV file
            for row_index, row in enumerate(reader): # Use enumerate for better error messages
                try:
                    # Extract data, stripping whitespace
                    train_num_str = row.get(CSV_HEADERS['train_number'], '').strip()
                    coach_type_name_str = row.get(CSV_HEADERS['coach_type_name'], '').strip()
                    coach_number_str = row.get(CSV_HEADERS['coach_number'], '').strip()

                    # Basic validation: ensure essential fields are not empty
                    if not all([train_num_str, coach_type_name_str, coach_number_str]):
                        print(f"Skipping row {row_index + 2} due to missing essential data. Row data: {row}")
                        coaches_skipped_count += 1
                        continue

                    # --- Fetch related objects ---
                    train_obj = None
                    coach_type_obj = None

                    try:
                        train_obj = Train.objects.get(number=train_num_str)
                    except Train.DoesNotExist:
                        print(f"Skipping row {row_index + 2}: Train with number '{train_num_str}' not found in DB. Row data: {row}.")
                        coaches_skipped_count += 1
                        continue

                    try:
                        # This lookup must find 'General Unreserved' if it exists in the CSV
                        coach_type_obj = CoachType.objects.get(name=coach_type_name_str)
                    except CoachType.DoesNotExist:
                        print(f"Skipping row {row_index + 2}: CoachType with name '{coach_type_name_str}' not found in DB. Row data: {row}.")
                        coaches_skipped_count += 1
                        continue

                    # Create or update Coach object
                    coach, created = Coach.objects.update_or_create(
                        train=train_obj,
                        coach_number=coach_number_str, # Unique together with train
                        defaults={
                            'coach_type': coach_type_obj,
                            'capacity': coach_type_obj.capacity
                        }
                    )
                    if created:
                        coaches_created_count += 1
                        # print(f"Created Coach: {train_obj.number} - {coach_number_str} ({coach_type_obj.name})") # Uncomment for verbose output
                    else:
                        coaches_updated_count += 1
                        # print(f"Updated Coach: {train_obj.number} - {coach_number_str} ({coach_type_obj.name})") # Uncomment for verbose output

                except Exception as e:
                    # Catch any other unexpected errors during individual row processing
                    print(f"An unexpected error occurred processing row {row_index + 2}: {row} - Error: {e}")
                    coaches_skipped_count += 1

            print(f"\nCoach import complete.")
            print(f"Total Coaches created: {coaches_created_count}")
            print(f"Total Coaches updated: {coaches_updated_count}")
            print(f"Total Coaches skipped: {coaches_skipped_count}")
            print(f"Current total Coaches in DB: {Coach.objects.count()}")

    except FileNotFoundError:
        print("\n\n" + "="*80)
        print(f"!!! FATAL ERROR: The CSV file '{CSV_FILE_PATH}' was NOT FOUND !!!")
        print("Please ensure the filename is EXACTLY correct (case-sensitive) and it's in the same directory as manage.py.")
        print(f"Expected path: D:\\indian_railway_project\\{CSV_FILE_PATH}")
        print("="*80 + "\n\n")
    except Exception as e:
        print(f"An unexpected error occurred during file processing (outside row loop): {e}")

if __name__ == '__main__':
    # Optional: Uncomment the lines below to clear existing Coach data before import.
    # from trains.models import Coach
    # print("Clearing existing Coach data...")
    # Coach.objects.all().delete()
    # print("Existing Coach data cleared.")

    import_coach_data()