import csv
import os

import django

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "railway_reservation.settings")
django.setup()

from trains.models import Coach, Seat

coaches = {
    (coach.train.number, coach.coach_number): coach
    for coach in Coach.objects.select_related("train").all()
}

batch = []
attempted = 0

with open("generated_seats.csv", newline="", encoding="utf-8") as seat_file:
    for row in csv.DictReader(seat_file):
        coach = coaches.get(
            (row["train_number"].strip(), row["coach_number"].strip())
        )
        if not coach:
            continue

        batch.append(
            Seat(
                coach=coach,
                seat_number=row["seat_number"].strip(),
                is_booked=row["is_booked"].strip().lower() == "true",
            )
        )

        if len(batch) >= 5000:
            attempted += len(batch)
            Seat.objects.bulk_create(batch, ignore_conflicts=True, batch_size=5000)
            batch.clear()

if batch:
    attempted += len(batch)
    Seat.objects.bulk_create(batch, ignore_conflicts=True, batch_size=5000)

print({"attempted": attempted, "stored": Seat.objects.count()})
