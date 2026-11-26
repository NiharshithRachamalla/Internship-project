print("--- DEBUG: Script execution started (generate_seats_data.py) ---")
import os
import django
import csv
import string

# Set up Django environment
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'railway_reservation.settings')
django.setup()

from trains.models import Coach, CoachType

# --- Configuration ---
# Output CSV file path for generated seats
OUTPUT_CSV_FILE_PATH = 'generated_seats.csv'

# Define seat numbering convention for different capacities/coach types
# This is a simplified approach; real seat numbering can be very complex.
# This will generate seats like 1, 2, 3... up to capacity.
# For berth-based coaches, we might use A, B, C... or specific numbers (e.g., 1-72 for 3A)
# For simplicity, we'll generate sequential numbers based on capacity.
# If you need specific berth numbers (Upper, Lower, Middle, Side Lower, Side Upper),
# that would require more intricate logic. For now, we'll just number them 1 to N.
# The `is_booked` field will always be False by default for new seats.
# --- End Configuration ---

def generate_seat_data_csv():
    """
    Generates a CSV file containing seat information for all coaches.
    Creates seats based on the capacity of each coach's type.
    """
    print(f"Starting generation of seat data to {OUTPUT_CSV_FILE_PATH}...")
    
    # Define CSV headers for the output file
    csv_headers = [
        'train_number',
        'coach_number',
        'seat_number',
        'is_booked' # Will be False by default
    ]

    seats_generated_count = 0
    coaches_skipped_count = 0

    try:
        with open(OUTPUT_CSV_FILE_PATH, mode='w', newline='', encoding='utf-8') as file:
            writer = csv.writer(file)
            writer.writerow(csv_headers) # Write the header row

            # Fetch all coaches
            all_coaches = Coach.objects.select_related('train', 'coach_type').all().order_by('train__number', 'coach_number')
            total_coaches = all_coaches.count()
            print(f"Processing seats for {total_coaches} coaches...")

            for coach_index, coach in enumerate(all_coaches):
                if not coach.coach_type:
                    # This should ideally not happen if CoachType import was successful
                    print(f"Warning: Coach {coach.train.number}-{coach.coach_number} has no associated CoachType. Skipping.")
                    coaches_skipped_count += 1
                    continue
                
                capacity = coach.coach_type.capacity
                
                if capacity <= 0:
                    print(f"Warning: CoachType '{coach.coach_type.name}' for Train {coach.train.number} has zero or negative capacity ({capacity}). Skipping seat generation.")
                    coaches_skipped_count += 1
                    continue

                for i in range(1, capacity + 1):
                    seat_number = str(i) # Simple sequential seat number (1, 2, 3...)
                    
                    writer.writerow([
                        coach.train.number,
                        coach.coach_number,
                        seat_number,
                        False # is_booked is False by default
                    ])
                    seats_generated_count += 1

                if (coach_index + 1) % 1000 == 0:
                    print(f"Processed {coach_index + 1}/{total_coaches} coaches for seats...")

        print(f"\nSeat data generation complete.")
        print(f"Total Seats generated: {seats_generated_count}")
        print(f"Total Coaches skipped (due to missing info or capacity issues): {coaches_skipped_count}")
        print(f"Generated CSV file: {OUTPUT_CSV_FILE_PATH}")

    except FileNotFoundError:
        print(f"Error: Could not create the output CSV file at '{OUTPUT_CSV_FILE_PATH}'. Check permissions or path.")
    except Exception as e:
        print(f"An unexpected error occurred during seat data generation: {e}")

if __name__ == '__main__':
    generate_seat_data_csv()