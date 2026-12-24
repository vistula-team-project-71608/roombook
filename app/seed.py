import datetime as dt

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Reservation, Room

ROOMS = [
    ("A101", "Building A", 120, True, False),
    ("A204", "Building A", 40, True, False),
    ("A210", "Building A", 24, False, False),
    ("B012", "Building B", 20, True, True),
    ("B115", "Building B", 28, True, True),
    ("C003", "Library", 8, False, False),
]

RESERVATIONS = [
    ("A101", "Mathematics lecture", "Dr. Nowak", 95, 8, 10),
    ("A101", "Operating systems lecture", "Dr. Zielinska", 80, 12, 14),
    ("A204", "English B2", "M. Kowalska", 25, 10, 12),
    ("B012", "Java laboratory", "P. Lewandowski", 18, 9, 11),
    ("B115", "Databases laboratory", "K. Wojcik", 26, 13, 16),
    ("C003", "Project group meeting", "Student council", 6, 15, 17),
]


def seed_demo_data(db: Session) -> None:
    if db.scalars(select(Room)).first() is not None:
        return

    rooms = {}
    for name, building, capacity, projector, computers in ROOMS:
        rooms[name] = Room(
            name=name,
            building=building,
            capacity=capacity,
            has_projector=projector,
            has_computers=computers,
        )
    db.add_all(rooms.values())

    for room_name, title, organizer, attendees, start, end in RESERVATIONS:
        db.add(
            Reservation(
                room=rooms[room_name],
                title=title,
                organizer=organizer,
                attendees=attendees,
                date=dt.date.today(),
                start_time=dt.time(start),
                end_time=dt.time(end),
            )
        )
    db.commit()
