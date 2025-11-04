#!/usr/bin/env python3
import os
import sys
from datetime import datetime, timedelta

# Ensure project root on path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app import app
from database.models import db, Event, TimeSlot


def create_timeslots_for_event(event: Event) -> int:
    # If event already has any slots, skip to keep idempotent
    """Create 2-hour TimeSlot records (9-11, 11-13, 13-15, 15-17) for each day of an Event between start_date and end_date; operation is idempotent.
    Parameters:
        - event (Event): Event instance with attributes id, start_date (date), end_date (date), and optional max_volunteers (int). Uses event.id for association and event.max_volunteers (defaults to 10 if falsy) to set slot capacity.
    Returns:
        - int: Number of TimeSlot records created. Returns 0 immediately if any TimeSlot already exists for the event (to keep the operation idempotent)."""
    existing = TimeSlot.query.filter_by(event_id=event.id).count()
    if existing > 0:
        return 0

    start_date = event.start_date
    end_date = event.end_date
    current_date = start_date
    created = 0

    while current_date <= end_date:
        # Create 2-hour slots from 9 AM to 5 PM (last slot 15-17)
        for hour in range(9, 17, 2):
            start_time = datetime.combine(current_date, datetime.min.time().replace(hour=hour))
            end_time = start_time + timedelta(hours=2)
            slot = TimeSlot(
                event_id=event.id,
                start_time=start_time,
                end_time=end_time,
                max_volunteers=event.max_volunteers or 10,
                current_volunteers=0,
                is_available=True,
            )
            db.session.add(slot)
            created += 1
        current_date += timedelta(days=1)

    return created


def main():
    """Scan all Event records within the Flask application context, create missing time slots for each event, commit created time slots, and print a summary.
    Parameters:
        - None (None): This function takes no parameters.
    Returns:
        - None: No return value; prints the number of events scanned and time slots created to stdout."""
    with app.app_context():
        total_events = 0
        total_created = 0
        for event in Event.query.order_by(Event.start_date.asc()).all():
            total_events += 1
            made = create_timeslots_for_event(event)
            if made:
                db.session.commit()
                total_created += made
        print(f"Events scanned: {total_events}")
        print(f"Time slots created: {total_created}")


if __name__ == "__main__":
    main()
