# D:\indian_railway_project\populate_coaches_seats.py

import os
import django
import random
from django.db import transaction, IntegrityError
from django.db.models import F
from collections import defaultdict # Added for coach_counter_per_train

# Set up Django environment
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'railway_reservation.settings')
django.setup()

from trains.models import Train, CoachType, Coach, Seat

# --- Configuration ---
# Define typical coach distribution and capacities
# These now EXACTLY match the CoachType names found in your database
COACH_DISTRIBUTION = {
    # Train Type : {CoachType Name: Number of coaches of this type}
    "Express": {
        "AC 3 Tier": 3,
        "AC 2 Tier": 2,
        "Sleeper Class": 8,       # Match DB: 'Sleeper Class'
        "General Unreserved": 3,  # Match DB: 'General Unreserved'
    },
    "Superfast": {
        "AC 3 Tier": 4,
        "AC 2 Tier": 2,
        "AC First Class": 1,      # Match DB: 'AC First Class'
        "Sleeper Class": 7,       # Match DB: 'Sleeper Class'
        "General Unreserved": 2,  # Match DB: 'General Unreserved'
    },
    "AC": { # For fully AC trains
        "AC First Class": 2,      # Match DB: 'AC First Class'
        "AC 2 Tier": 4,
        "AC 3 Tier": 8,
    },
    "Passenger": {
        "General Unreserved": 10, # Match DB: 'General Unreserved'
        "Sleeper Class": 2        # Match DB: 'Sleeper Class'
    },
    "Local": {
        "General Unreserved": 15  # Match DB: 'General Unreserved' (assuming this is your "General" type)
    }
    # Add more train types/coach distributions as needed for your data
}

# Define seat number patterns per coach type
# These now EXACTLY match the CoachType names found in your database
SEAT_NUMBER_PATTERNS = {
    "AC 3 Tier": lambda capacity: [f"{i}{char}" for i in range(1, (capacity // 6) + 1) for char in ['A', 'B', 'C', 'D', 'E', 'F']],
    "AC 2 Tier": lambda capacity: [f"{i}{char}" for i in range(1, (capacity // 4) + 1) for char in ['A', 'B', 'C', 'D']],
    "AC First Class": lambda capacity: [f"{i}{char}" for i in range(1, (capacity // 2) + 1) for char in ['A', 'B']], # Match DB: 'AC First Class'
    "Sleeper Class": lambda capacity: [f"{i}{char}" for i in range(1, (capacity // 8) + 1) for char in ['A', 'B', 'C', 'D', 'E', 'F', 'G', 'H']], # Match DB: 'Sleeper Class'
    "General Unreserved": lambda capacity: [f"{i}" for i in range(1, capacity + 1)], # Match DB: 'General Unreserved'
    "Executive Chair Car": lambda capacity: [f"{i}{char}" for i in range(1, (capacity // 2) + 1) for char in ['A', 'B']],
    "AC Chair Car": lambda capacity: [f"{i}{char}" for i in range(1, (capacity // 4) + 1) for char in ['A', 'B', 'C', 'D']],
    "First Class": lambda capacity: [f"{i}{char}" for i in range(1, (capacity // 2) + 1) for char in ['A', 'B']], # Match DB: 'First Class'
    "Second Seating": lambda capacity: [f"{i}" for i in range(1, capacity + 1)], # Match DB: 'Second Seating'
}

# --- End Configuration ---

def populate_coaches_and_seats():
    print("--- Starting population of Coach and Seat data directly to DB ---")

    all_trains = Train.objects.all()
    all_coach_types_by_name = {ct.name: ct for ct in CoachType.objects.all()}

    coaches_to_create_bulk = []
    seats_to_create_bulk = []

    total_coaches_prepared = 0
    total_seats_prepared = 0
    
    print(f"Processing {all_trains.count()} trains to generate coaches and seats...")

    for train_index, train in enumerate(all_trains):
        if (train_index + 1) % 100 == 0:
            print(f"  Processed {train_index + 1}/{all_trains.count()} trains for generation...")

        train_type_coaches = COACH_DISTRIBUTION.get(train.train_type, {})
        if not train_type_coaches:
            # Fallback to 'Express' if train.train_type is not in COACH_DISTRIBUTION
            # If 'Express' itself is not defined, this will be an empty dict.
            train_type_coaches = COACH_DISTRIBUTION.get("Express", {})
            if not train_type_coaches:
                print(f"Warning: No valid coach distribution found for train type '{train.train_type}' for Train {train.number}, and 'Express' fallback not defined. Skipping coach generation for this train.")
                continue


        coach_counter_per_train = defaultdict(int) # Use defaultdict for automatic initialization

        for coach_type_name, num_coaches in train_type_coaches.items():
            coach_type_obj = all_coach_types_by_name.get(coach_type_name)
            if not coach_type_obj:
                # This warning means the name in COACH_DISTRIBUTION is incorrect or not in DB.
                # It should no longer appear if COACH_DISTRIBUTION names are fixed and CoachTypes are in DB.
                print(f"Warning: CoachType '{coach_type_name}' found in COACH_DISTRIBUTION but NOT in database. Skipping coach generation for this type on Train {train.number}.")
                continue

            for i in range(num_coaches):
                coach_counter_per_train[coach_type_name] += 1 # Increment for this specific coach type
                
                # Logic to determine coach prefix based on coach_type_name
                prefix_map = {
                    "AC 3 Tier": 'B',
                    "AC 2 Tier": 'A',
                    "General Unreserved": 'GEN',
                    "AC First Class": 'H',
                    "Executive Chair Car": 'E',
                    "AC Chair Car": 'C',
                    "First Class": 'F',
                    "Second Seating": 'S',
                    "Sleeper Class": 'S', # Note: Both Second Seating and Sleeper Class might use 'S'
                }
                prefix = prefix_map.get(coach_type_name, ''.join(word[0] for word in coach_type_name.split() if word[0].isupper())) # Fallback to acronym if not in map

                coach_number = f"{prefix}{coach_counter_per_train[coach_type_name]}"
                
                coach_capacity = coach_type_obj.capacity 

                coach_obj = Coach(
                    train=train,
                    coach_type=coach_type_obj,
                    coach_number=coach_number,
                    capacity=coach_capacity
                )
                coaches_to_create_bulk.append(coach_obj)
                total_coaches_prepared += 1

    print(f"\nPrepared {total_coaches_prepared} coaches for bulk creation. Saving coaches...")
    
    # --- Bulk Create Coaches ---
    try:
        with transaction.atomic():
            Coach.objects.bulk_create(coaches_to_create_bulk, batch_size=1000)
        print(f"Successfully saved {total_coaches_prepared} coaches.")
    except IntegrityError as e:
        print(f"FATAL ERROR: IntegrityError during bulk creation of coaches: {e}")
        print("This means you likely have duplicate (train, coach_number) combinations being generated or existing in DB.")
        print("ACTION REQUIRED: Ensure your Coach table was EMPTY before running this script.")
        print("Please run `python manage.py shell` and execute `from trains.models import Coach, Seat; Coach.objects.all().delete(); Seat.objects.all().delete()`.")
        print("Exiting to prevent further issues.")
        return # Exit if coaches couldn't be created cleanly
    except Exception as e:
        print(f"An unexpected error occurred during bulk creation of coaches: {e}")
        return

    # --- Generate and Bulk Create Seats ---
    # Fetch all coaches again from the DB now that they have their primary keys (IDs)
    all_coaches_in_db = Coach.objects.select_related('coach_type', 'train').all()
    print(f"Generating seats for {all_coaches_in_db.count()} coaches...")

    for coach_index, coach in enumerate(all_coaches_in_db):
        if (coach_index + 1) % 5000 == 0:
            print(f"  Processed {coach_index + 1}/{all_coaches_in_db.count()} coaches for seat generation...")

        seat_pattern_func = SEAT_NUMBER_PATTERNS.get(coach.coach_type.name)
        
        if not seat_pattern_func:
            print(f"Warning: No specific seat pattern found for coach type '{coach.coach_type.name}'. Generating simple sequential numbers for coach {coach.coach_number} (Train: {coach.train.number}).")
            generated_seat_numbers = [f"{j}" for j in range(1, coach.capacity + 1)]
        else:
            generated_seat_numbers = seat_pattern_func(coach.capacity)

        for seat_num in generated_seat_numbers:
            seats_to_create_bulk.append(
                Seat(
                    coach=coach,
                    seat_number=seat_num,
                    is_booked=False
                )
            )
            total_seats_prepared += 1

    print(f"\nPrepared {total_seats_prepared} seats for bulk creation. Saving seats...")
    try:
        with transaction.atomic():
            Seat.objects.bulk_create(seats_to_create_bulk, batch_size=5000)
        print(f"Successfully saved {total_seats_prepared} seats.")
    except IntegrityError as e:
        print(f"FATAL ERROR: IntegrityError during bulk creation of seats: {e}")
        print("This means you likely have duplicate (coach, seat_number) combinations being generated or existing in DB.")
        print("ACTION REQUIRED: Ensure your Seat table was EMPTY before running this script.")
        print("Please run `python manage.py shell` and execute `from trains.models import Coach, Seat; Coach.objects.all().delete(); Seat.objects.all().delete()`.")
        print("Exiting to prevent further issues.")
        return
    except Exception as e:
        print(f"An unexpected error occurred during bulk creation of seats: {e}")
        return

    print(f"\n--- Coach and Seat population complete. ---")
    print(f"Total Coaches created and saved: {Coach.objects.count()}")
    print(f"Total Seats created and saved: {Seat.objects.count()}")


if __name__ == '__main__':
    print("--- Starting populate_coaches_seats.py execution ---")
    print("REMINDER: Ensure Coach and Seat tables are EMPTY for a clean run.")
    # The actual clearing happens manually in the shell for safety and verification
    populate_coaches_and_seats()

