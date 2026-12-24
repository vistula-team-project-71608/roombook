# Architecture

## Overview

RoomBook is a single application with three layers. FastAPI serves both the REST API and the static web interface, so one process and one address are enough to run the system.

| Layer | Location | Responsibility |
|---|---|---|
| Presentation | `app/static` | Displays the timetable and forms, calls the REST API |
| API and rules | `app/routers`, `app/schemas.py` | Handles requests, validates data, enforces booking rules |
| Persistence | `app/models.py`, `app/database.py` | Maps objects to SQL tables |

## Database

```mermaid
erDiagram
    ROOMS ||--o{ RESERVATIONS : has
    ROOMS {
        int id PK
        string name UK
        string building
        int capacity
        bool has_projector
        bool has_computers
    }
    RESERVATIONS {
        int id PK
        int room_id FK
        string title
        string organizer
        int attendees
        date date
        time start_time
        time end_time
    }
```

## Creating a reservation

```mermaid
sequenceDiagram
    participant B as Browser
    participant A as REST API
    participant D as SQLite
    B->>A: POST /api/reservations
    A->>A: Validate fields and time range
    A->>D: Read the room and overlapping reservations
    alt Room is free
        A->>D: Insert the reservation
        A-->>B: 201 Created
    else Room is taken
        A-->>B: 409 Conflict
    end
```

## Booking rules

1. A reservation starts and ends between 08:00 and 20:00, in 15-minute steps.
2. The end time is later than the start time.
3. The date is today or later.
4. The number of people does not exceed the room capacity.
5. Two reservations of one room do not overlap.

Two reservations overlap when each of them starts before the other one ends:

```
existing.start_time < new.end_time AND existing.end_time > new.start_time
```

A reservation from 10:00 to 12:00 therefore does not block one that starts at 12:00.

## Design decisions

**SQLite** stores data in one file and needs no separate server, which keeps the setup short. SQLAlchemy separates the code from the database engine.

**Rules on the server** protect the data for every client. The interface displays the message returned by the API.

**A lock around saving** makes the overlap check and the insert one operation. Without it, two simultaneous requests could both find the room free. The lock works inside one process, so the application should run with one worker.

**Protected rooms** cannot be deleted while they have upcoming reservations. Deleting a room also removes its past reservations.

**Plain JavaScript** is sufficient for three views and requires no build step.

## Limitations

- There are no user accounts, so every visitor can change every reservation.
- Reservations cannot repeat automatically every week.
