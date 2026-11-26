# D:\indian_railway_project\import_train_data.py

import os
import django
import csv
from django.db import transaction

# Set up Django environment
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'railway_reservation.settings')
django.setup()

from trains.models import Train, TrainType

def import_train_data(csv_file_path='trains.csv'):
    print(f"--- Starting import of train data from {csv_file_path} ---")

    # Clear existing Train and TrainType data to prevent duplicates on re-run
    Train.objects.all().delete()
    TrainType.objects.all().delete() 
    print("Existing Train and TrainType data cleared.")

    trains_to_create = []
    train_type_cache = {}

    with open(csv_file_path, mode='r', encoding='utf-8') as file:
        reader = csv.DictReader(file)
        
        headers = [h.strip().lower() for h in reader.fieldnames]
        has_runs_daily_col = 'runs_daily' in headers
        has_train_type_col = 'train_type' in headers

        if not has_train_type_col:
            print("WARNING: 'train_type' column not found in trains.csv. Assuming default 'Express' type for all trains.")
            TrainType.objects.get_or_create(name='Express')
            train_type_cache['express'] = TrainType.objects.get(name='Express')

        for row_num, row in enumerate(reader):
            try:
                train_number = row.get('train_number', row.get('Train Number')).strip()
                train_name = row.get('train_name', row.get('Train Name')).strip()
                
                train_type_name = None
                if has_train_type_col:
                    train_type_name = row.get('train_type', row.get('Train Type')).strip()
                
                if not train_type_name:
                    train_type_name = 'Express'

                train_type_obj = train_type_cache.get(train_type_name.lower())
                if not train_type_obj:
                    train_type_obj, created = TrainType.objects.get_or_create(name=train_type_name)
                    train_type_cache[train_type_name.lower()] = train_type_obj
                    if created:
                        print(f"  Created new TrainType: {train_type_name}")

                runs_daily = False
                if has_runs_daily_col:
                    runs_daily_str = row.get('runs_daily', '').strip()
                    runs_daily = (runs_daily_str == '1') # Correctly converts '1' to True

                trains_to_create.append(
                    Train(
                        number=train_number,
                        name=train_name,
                        train_type=train_type_obj,
                        runs_daily=runs_daily
                    )
                )
            except KeyError as e:
                print(f"Error: Missing expected column in trains.csv row {row_num + 2}: {e}. Skipping row.")
                print(f"Row content: {row}")
            except Exception as e:
                print(f"An unexpected error occurred while processing row {row_num + 2}: {e}")
                print(f"Row content: {row}")

    print(f"Prepared {len(trains_to_create)} trains for bulk creation.")

    try:
        with transaction.atomic():
            Train.objects.bulk_create(trains_to_create, batch_size=1000)
        print(f"Successfully imported {len(trains_to_create)} trains.")
    except Exception as e:
        print(f"Error during bulk creation of trains: {e}")
        print("Attempting individual train creation for detailed error messages...")
        successful_count = 0
        for train_obj in trains_to_create:
            try:
                train_obj.save()
                successful_count += 1
            except Exception as individual_e:
                print(f"  Failed to save train {train_obj.number} - {train_obj.name}: {individual_e}")
        print(f"Successfully saved {successful_count} trains individually after bulk failure.")

if __name__ == '__main__':
    import_train_data('trains.csv')
