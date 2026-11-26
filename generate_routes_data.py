print("--- DEBUG: Script execution started (generate_routes_data.py) ---")
import os
import django
import csv
from datetime import datetime, timedelta

# Set up Django environment
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'railway_reservation.settings')
django.setup()

from trains.models import Train, Station, TrainStop, Route # Import Route model
from django.db.models import F # For F expressions in queries

# --- Configuration ---
# Output CSV file path for generated routes
OUTPUT_CSV_FILE_PATH = 'generated_routes.csv'
# --- End Configuration ---

def generate_route_data_csv():
    """
    Generates a CSV file containing route information (segments between train stops).
    Calculates distance and duration for each segment.
    Outputs duration in total seconds for compatibility with DurationField.
    """
    print(f"Starting generation of route data to {OUTPUT_CSV_FILE_PATH}...")
    
    # Define CSV headers for the output file
    # Note: Using 'duration_seconds' in CSV as we'll convert to timedelta on import
    csv_headers = [
        'train_number',
        'source_station_code',
        'destination_station_code',
        'distance_km',        # Still distance_km in CSV
        'duration_seconds'    # Changed to duration_seconds in CSV
    ]

    routes_generated_count = 0
    routes_skipped_count = 0

    try:
        with open(OUTPUT_CSV_FILE_PATH, mode='w', newline='', encoding='utf-8') as file:
            writer = csv.writer(file)
            writer.writerow(csv_headers) # Write the header row

            # Get all trains
            all_trains = Train.objects.all().order_by('number')
            total_trains = all_trains.count()
            print(f"Processing routes for {total_trains} trains...")

            for train_index, train in enumerate(all_trains):
                # Get all train stops for the current train, ordered by sequence and day
                # F('day') ensures multi-day journeys are ordered correctly before F('order')
                train_stops = TrainStop.objects.filter(train=train).order_by('day', 'order')

                if train_stops.count() < 2:
                    # A route needs at least two stops (source and destination)
                    # print(f"Skipping Train {train.number}: Less than 2 stops found ({train_stops.count()} stops).")
                    continue

                # Iterate through stops to create segments (routes)
                for i in range(train_stops.count() - 1):
                    source_stop = train_stops[i]
                    destination_stop = train_stops[i+1]

                    # Ensure both stops have valid arrival/departure times
                    if not source_stop.departure_time or not destination_stop.arrival_time:
                        # print(f"Skipping route segment for Train {train.number} between {source_stop.station.code} and {destination_stop.station.code}: Missing arrival/departure time.")
                        routes_skipped_count += 1
                        continue

                    # Calculate distance for this segment
                    # Assuming TrainStop.distance is cumulative from the start of the journey
                    segment_distance = destination_stop.distance - source_stop.distance
                    if segment_distance < 0:
                        # print(f"Warning: Negative distance for Train {train.number} between {source_stop.station.code} and {destination_stop.station.code}. Skipping segment.")
                        routes_skipped_count += 1
                        continue

                    # Calculate duration for this segment in total seconds
                    duration_td = destination_stop.arrival_time - source_stop.departure_time

                    # Handle overnight journeys or cross-midnight
                    # If duration is negative, it means the destination arrival is on a subsequent day
                    if duration_td.total_seconds() < 0:
                        # Add a day to the destination arrival time if it's earlier than departure time
                        duration_td = destination_stop.arrival_time + timedelta(days=1) - source_stop.departure_time
                        if duration_td.total_seconds() < 0: # Still negative means error or very long journey
                            # print(f"Warning: Still negative duration after adjusting for 24h. Train {train.number} between {source_stop.station.code} and {destination_stop.station.code}. Skipping segment.")
                            routes_skipped_count += 1
                            continue

                    total_duration_seconds = int(duration_td.total_seconds()) # Convert to integer seconds

                    # Write the route data to the CSV
                    writer.writerow([
                        train.number,
                        source_stop.station.code,
                        destination_stop.station.code,
                        segment_distance,
                        total_duration_seconds # Write seconds to CSV
                    ])
                    routes_generated_count += 1

                if (train_index + 1) % 100 == 0:
                    print(f"Processed {train_index + 1}/{total_trains} trains...")

        print(f"\nRoute data generation complete.")
        print(f"Total Routes generated: {routes_generated_count}")
        print(f"Total Routes skipped: {routes_skipped_count}")
        print(f"Generated CSV file: {OUTPUT_CSV_FILE_PATH}")

    except FileNotFoundError:
        print(f"Error: Could not create the output CSV file at '{OUTPUT_CSV_FILE_PATH}'. Check permissions or path.")
    except Exception as e:
        print(f"An unexpected error occurred during route data generation: {e}")

if __name__ == '__main__':
    generate_route_data_csv()