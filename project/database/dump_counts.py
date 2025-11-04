#!/usr/bin/env python3
import os, sys
# Ensure project root on path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app import app
from database.models import db, User, NGO, Volunteer, Donor, Event, Project, Message, Resource, TimeSlot, Booking, AdminAuditLog


def main():
    """Print counts of database records for various models within the Flask application context.
    Parameters:
        - None: This function does not accept any parameters.
    Returns:
        - None: Prints the counts of Users, NGOs, Volunteers, Donors, Events, Projects, Messages, Resources, TimeSlots, Bookings, and AdminAuditLogs to standard output and returns None."""
    with app.app_context():
        print(f"Users: {User.query.count()}")
        print(f"NGOs: {NGO.query.count()}")
        print(f"Volunteers: {Volunteer.query.count()}")
        print(f"Donors: {Donor.query.count()}")
        print(f"Events: {Event.query.count()}")
        print(f"Projects: {Project.query.count()}")
        print(f"Messages: {Message.query.count()}")
        print(f"Resources: {Resource.query.count()}")
        print(f"TimeSlots: {TimeSlot.query.count()}")
        print(f"Bookings: {Booking.query.count()}")
        print(f"AdminAuditLogs: {AdminAuditLog.query.count()}")


if __name__ == "__main__":
    main()
