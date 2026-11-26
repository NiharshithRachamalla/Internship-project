# D:\indian_railway_project\import_train_stops.py

import os
import django
import csv
from datetime import datetime, time
from django.db import transaction

# Set up Django environment
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'railway_reservation.settings')
django.setup()

from trains.models import Train, Station, TrainStop

def import_train_stops_data(csv_file_path='train_stops.csv'):
    print(f"--- Starting import of train stop data from {csv_file_path} ---")
    
    print("Clearing existing TrainStop data before import...")
    TrainStop.objects.all().delete()
    print("Existing TrainStop data cleared.")

    try:
        with open(csv_file_path, 'r', encoding='utf-8') as file:
            reader = csv.DictReader(file)

            CSV_COLUMNS = {
                'train_number_csv': 'train_number',
                'station_code_csv': 'source_station_code',
                'arrival_time_csv': 'Arrival time',
                'departure_time_csv': 'Departure Time',
                'order_csv': 'SEQ',
                'distance_csv': 'distance_km',
                'day_csv': 'day of jou',
            }

            required_csv_headers_found = [
                CSV_COLUMNS['train_number_csv'],
                CSV_COLUMNS['station_code_csv'],
                CSV_COLUMNS['order_csv'],
                CSV_COLUMNS['distance_csv'],
            ]
            
            if not all(col in reader.fieldnames for col in required_csv_headers_found):
                print(f"Error: Missing essential columns in {csv_file_path}.")
                print(f"Expected basic columns: {required_csv_headers_found}")
                print(f"Found in CSV: {reader.fieldnames}")
                print("Please ensure your CSV file has these exact column headers.")
                return

            train_cache = {t.number: t for t in Train.objects.all()}
            station_cache = {s.code: s for s in Station.objects.all()}

            train_stops_to_create = []
            processed_daily_base_stops = set() 

            for row_num, row in enumerate(reader, 2):
                train_number = row.get(CSV_COLUMNS['train_number_csv'], '').strip()
                station_code = row.get(CSV_COLUMNS['station_code_csv'], '').strip()
                
                if not all([train_number, station_code]):
                    print(f"Skipping row {row_num} due to empty train number or station code. Row: {row}")
                    continue

                train_obj = train_cache.get(train_number)
                station_obj = station_cache.get(station_code)

                if not train_obj:
                    print(f"Skipping row {row_num}: Train with number '{train_number}' not found in DB. Row: {row}")
                    continue
                if not station_obj:
                    print(f"Skipping row {row_num}: Station with code '{station_code}' not found in DB. Row: {row}")
                    continue

                try: 
                    order_str = row.get(CSV_COLUMNS['order_csv'], '').strip()
                    distance_str = row.get(CSV_COLUMNS['distance_csv'], '').strip()
                    day_str = row.get(CSV_COLUMNS['day_csv'], '').strip()

                    if not all([order_str, distance_str]):
                        print(f"Skipping row {row_num} due to empty essential data (order or distance). Row: {row}")
                        continue

                    order = int(order_str)
                    distance = float(distance_str)
                    
                    parsed_arrival_t = None
                    arrival_time_str = row.get(CSV_COLUMNS['arrival_time_csv'], '').strip()
                    if arrival_time_str:
                        try:
                            # --- MODIFIED: Changed time parsing to match YYYY-MM-DD HH:MM:SS ---
                            parsed_arrival_t = datetime.strptime(arrival_time_str, '%Y-%m-%d %H:%M:%S').time()
                        except ValueError:
                            print(f"Warning: Row {row_num}: Could not parse arrival time '{arrival_time_str}'. Expected YYYY-MM-DD HH:MM:SS. Setting to None.")

                    parsed_departure_t = None
                    departure_time_str = row.get(CSV_COLUMNS['departure_time_csv'], '').strip()
                    if departure_time_str:
                        try:
                            # --- MODIFIED: Changed time parsing to match YYYY-MM-DD HH:MM:SS ---
                            parsed_departure_t = datetime.strptime(departure_time_str, '%Y-%m-%d %H:%M:%S').time()
                        except ValueError:
                            print(f"Warning: Row {row_num}: Could not parse departure time '{departure_time_str}'. Expected YYYY-MM-DD HH:MM:SS. Setting to None.")

                    if train_obj.runs_daily:
                        # Use a simpler key for base stops to avoid processing the same base stop multiple times
                        base_stop_key = (train_obj.number, station_obj.code, order)
                        
                        if base_stop_key not in processed_daily_base_stops:
                            print(f"  Generating 7 daily stops for daily train {train_obj.number} at {station_obj.code} (Order: {order}).")
                            for day_num in range(1, 8):
                                train_stops_to_create.append(
                                    TrainStop(
                                        train=train_obj,
                                        station=station_obj,
                                        arrival_time=parsed_arrival_t,
                                        departure_time=parsed_departure_t,
                                        order=order,
                                        distance=distance,
                                        day=day_num
                                    )
                                )
                            processed_daily_base_stops.add(base_stop_key)
                        else:
                            print(f"  Skipping duplicate base stop entry for daily train {train_obj.number} at {station_obj.code} (Order: {order}). Already processed for all 7 days.")
                    else:
                        if not day_str:
                            print(f"Skipping row {row_num}: Non-daily train {train_obj.number} missing 'day of jou' value. Row: {row}")
                            continue
                        
                        try:
                            day = int(day_str)
                            if not 1 <= day <= 7:
                                print(f"Skipping row {row_num}: Invalid day value {day_str}. Must be 1-7 for non-daily train. Row: {row}")
                                continue
                        except ValueError:
                            print(f"Skipping row {row_num}: 'day of jou' '{day_str}' is not an integer. Row: {row}")
                            continue

                        train_stops_to_create.append(
                            TrainStop(
                                train=train_obj,
                                station=station_obj,
                                arrival_time=parsed_arrival_t,
                                departure_time=parsed_departure_t,
                                order=order,
                                distance=distance,
                                day=day
                            )
                        )

                except ValueError as ve:
                    print(f"Skipping row {row_num} due to data conversion error ({ve}): {row}")
                except Exception as e:
                    print(f"An unexpected error occurred at row {row_num} during row parsing: {e}. Row: {row}")

            created_count = 0
            chunk_size = 5000
            print(f"Attempting to bulk create {len(train_stops_to_create)} TrainStop objects...")
            for i in range(0, len(train_stops_to_create), chunk_size):
                chunk = train_stops_to_create[i:i+chunk_size]
                try:
                    TrainStop.objects.bulk_create(chunk, ignore_conflicts=True)
                    created_count += len(chunk)
                except Exception as e:
                    print(f"Error during bulk_create for a chunk (rows {i} to {i+len(chunk)}): {e}")
                    for stop_obj in chunk:
                        try:
                            stop_obj.save()
                            created_count += 1
                        except Exception as inner_e:
                            print(f"Could not save individual stop for train {stop_obj.train.number}, station {stop_obj.station.code}, day {stop_obj.day}: {inner_e}")
                            
            print(f"\nTrain Stop import complete.")
            print(f"Total Train Stops attempted to create: {len(train_stops_to_create)}")
            print(f"Total Train Stops successfully created (approx, may include ignored duplicates): {created_count}")
            print(f"Current total Train Stops in DB: {TrainStop.objects.count()}")

    except FileNotFoundError:
        print("\n\n" + "="*80)
        print(f"!!! FATAL ERROR: The CSV file '{csv_file_path}' was NOT FOUND !!!")
        print("Please ensure the filename is EXACTLY correct (case-sensitive) and it's in the same directory as manage.py.")
        print(f"Expected path: D:\\indian_railway_project\\{csv_file_path}")
        print("="*80 + "\n\n")
    except Exception as e:
        print(f"An unexpected error occurred during file processing: {e}")

if __name__ == '__main__':
    try:
        import_train_stops_data('train_stops.csv')
    except Exception as e:
        print(f"Error executing import_train_stops_data: {e}")
