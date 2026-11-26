print("--- DEBUG: Script execution started (import_stations.py) ---")
import os
import django
import csv

# Set up Django environment
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'railway_reservation.settings')
django.setup()

from trains.models import Station

# --- Configuration ---
# Path to your stations CSV file
# Ensure this file is in the same directory as manage.py
CSV_FILE_PATH = 'stations.csv' # <--- CONFIRM THIS MATCHES YOUR ACTUAL STATIONS CSV FILENAME EXACTLY!

# Adjust column headers to match your stations.csv exactly
# Example headers (adjust if yours are different): 'code', 'name', 'city', 'state'
CSV_HEADERS = {
    'station_code': 'code', # The column header in your CSV for the station code
    'station_name': 'name', # The column header in your CSV for the station name
    'station_city': 'city', # The column header in your CSV for the station city
    'station_state': 'state', # The column header in your CSV for the station state
}
# --- End Configuration ---

def import_station_data():
    """
    Imports station data from the specified CSV_FILE_PATH into the Django Station model.
    """
    print(f"Starting import of station data from {CSV_FILE_PATH}...")
    try:
        with open(CSV_FILE_PATH, mode='r', encoding='utf-8') as file:
            reader = csv.DictReader(file)
            stations_created_count = 0
            stations_updated_count = 0
            stations_skipped_count = 0

            # --- Initial checks on CSV headers ---
            if not reader.fieldnames:
                print(f"ERROR: The CSV file '{CSV_FILE_PATH}' appears to be empty or has no header row. Skipping import.")
                return

            # Check if all required headers are present in the CSV file's first row
            # Only check for the values that are actually used in the script
            required_csv_headers_used = [
                CSV_HEADERS['station_code'],
                CSV_HEADERS['station_name'],
                CSV_HEADERS['station_city'],
                CSV_HEADERS['station_state']
            ]
            missing_headers = [h for h in required_csv_headers_used if h not in reader.fieldnames]
            if missing_headers:
                print(f"ERROR: Missing required headers in CSV file '{CSV_FILE_PATH}': {', '.join(missing_headers)}. Please check your CSV column names and ensure they match the script's CSV_HEADERS config.")
                return

            # Iterate through each row in the CSV file
            for row_index, row in enumerate(reader): # Use enumerate for better error messages
                try:
                    # Extract data, stripping whitespace
                    code = row.get(CSV_HEADERS['station_code'], '').strip()
                    name = row.get(CSV_HEADERS['station_name'], '').strip()
                    city = row.get(CSV_HEADERS['station_city'], '').strip()
                    state = row.get(CSV_HEADERS['station_state'], '').strip()

                    # Basic validation: ensure essential fields are not empty
                    if not all([code, name, city, state]):
                        print(f"Skipping row {row_index + 2} due to missing essential data (code, name, city, or state). Row data: {row}")
                        stations_skipped_count += 1
                        continue

                    # Create or update Station object
                    station, created = Station.objects.update_or_create(
                        code=code, # Use code as the unique identifier for update_or_create
                        defaults={
                            'name': name,
                            'city': city,
                            'state': state
                        }
                    )
                    if created:
                        stations_created_count += 1
                        # print(f"Created Station: {station.code} - {station.name}") # Uncomment for verbose output
                    else:
                        stations_updated_count += 1
                        # print(f"Updated Station: {station.code} - {station.name}") # Uncomment for verbose output

                except Exception as e:
                    # Catch any unexpected errors during individual row processing
                    print(f"An unexpected error occurred processing row {row_index + 2}: {row} - Error: {e}")
                    stations_skipped_count += 1

            print(f"\nStation import complete.")
            print(f"Total Stations created: {stations_created_count}")
            print(f"Total Stations updated: {stations_updated_count}")
            print(f"Total Stations skipped: {stations_skipped_count}")
            print(f"Current total Stations in DB: {Station.objects.count()}")

    except FileNotFoundError:
        # Specific error for when the CSV file itself is not found
        print("\n\n" + "="*80)
        print(f"!!! FATAL ERROR: The CSV file '{CSV_FILE_PATH}' was NOT FOUND !!!")
        print("Please ensure the filename is EXACTLY correct (case-sensitive) and it's in the same directory as manage.py.")
        print(f"Expected path: D:\\indian_railway_project\\{CSV_FILE_PATH}")
        print("="*80 + "\n\n")
    except Exception as e:
        # General catch-all for errors outside the file reading loop
        print(f"An unexpected error occurred during file processing (outside row loop): {e}")

if __name__ == '__main__':
    # This block is executed when the script is run directly.
    # Optional: Uncomment the lines below to clear existing Station data before import.
    # This is often useful for a clean start with new data, especially if you have a comprehensive CSV.
    # from trains.models import Station
    # print("Clearing existing Station data...")
    # Station.objects.all().delete()
    # print("Existing Station data cleared.")

    import_station_data()
