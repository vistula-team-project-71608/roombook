# RoomBook

RoomBook is a web application for reserving university rooms. It shows the whole day for every room on one timetable, finds rooms that are free at a given time and prevents double bookings.

![Daily schedule](docs/screenshots/schedule.png)

## Authors and contributions

| Student | Student ID | GitHub | Area of responsibility | Changes |
|---|---|---|---|---|
| Kyrylo Yun | 71608 | [vistula-team-project-71608](https://github.com/vistula-team-project-71608) | Backend: REST API, booking rules, database, API tests | [Pull Requests](https://github.com/vistula-team-project-71608/roombook/pulls?q=is%3Apr+author%3Avistula-team-project-71608) |
| Artem Yuhai | 72709 | [vistula-team-project-72709](https://github.com/vistula-team-project-72709) | Frontend: timetable, building and organizer filters, forms, room search, mobile layout, documentation | [Pull Requests](https://github.com/vistula-team-project-71608/roombook/pulls?q=is%3Apr+author%3Avistula-team-project-72709) |

## Links

- Repository: https://github.com/vistula-team-project-71608/roombook
- Demonstration: run locally with the instructions below, then open http://localhost:8000
- Architecture documentation: [docs/architecture.md](docs/architecture.md)

## Features

- Daily timetable of all rooms from 08:00 to 20:00
- Schedule filters by building and organizer
- Creating, changing and cancelling reservations
- Adding, editing and deleting rooms
- Searching for free rooms by date, time, number of people and equipment
- Rejecting reservations that overlap, exceed the room capacity or fall in the past
- Data stored in an SQL database and kept after a restart
- Layout for desktop and mobile screens

### Filtering the schedule

Select a building to see its rooms, including those with no bookings. Type part of an organizer's name to show only rooms with matching reservations. The search ignores capitalization and spaces at the beginning and end of the name.

On the first day of a fresh demo database, choose **Building A** and enter **Nowak**. Room A101 shows the mathematics lecture in yellow. The other lecture appears as a grey **Busy** block so its time slot stays occupied. Switch to **Building B** to see the no-match message.

Both filters stay active when you change the date. **Reset filters** restores the full schedule for the selected day.

## Technology

| Part | Technology |
|---|---|
| Backend | Python, FastAPI, Pydantic |
| Persistence | SQLAlchemy, SQLite |
| Frontend | HTML, CSS, JavaScript |
| Tests | pytest |

## Architecture

```mermaid
flowchart LR
    UI["Web interface<br>HTML, CSS, JavaScript"] -->|"HTTP and JSON"| API["REST API<br>FastAPI"]
    API --> VAL["Validation<br>Pydantic"]
    API --> ORM["Models<br>SQLAlchemy"]
    ORM --> DB[("SQLite<br>roombook.db")]
```

```
app/
  main.py            application start, error format, static files
  database.py        database connection
  models.py          Room and Reservation tables
  schemas.py         request and response validation
  seed.py            demo data for an empty database
  routers/           REST endpoints
  static/            web interface
tests/               API tests
docs/                architecture description and screenshots
```

## Setup

Requirements: Python 3.11 or newer and Git.

```
git clone https://github.com/vistula-team-project-71608/roombook.git
cd roombook
```

Windows:

```
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
.venv\Scripts\python -m uvicorn app.main:app
```

Linux and macOS:

```
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python -m uvicorn app.main:app
```

Open http://localhost:8000. Interactive API documentation is available at http://localhost:8000/docs.

The file `roombook.db` is created on the first start together with demo rooms and reservations for the current day. To return to the demo data, stop the application, delete this file and start again.

The database location can be changed with the `DATABASE_URL` environment variable. The default value is `sqlite:///./roombook.db`.

## Tests

Windows:

```
.venv\Scripts\python -m pytest
```

Linux and macOS:

```
.venv/bin/python -m pytest
```

The tests use a separate in-memory database and do not change `roombook.db`.

## REST API

| Method | Path | Description |
|---|---|---|
| GET | `/api/rooms` | List rooms, optional `building` |
| GET | `/api/rooms/available` | Find free rooms |
| GET | `/api/rooms/{id}` | Get a room |
| POST | `/api/rooms` | Add a room |
| PUT | `/api/rooms/{id}` | Update a room |
| DELETE | `/api/rooms/{id}` | Delete a room |
| GET | `/api/reservations` | List reservations, optional `date` and `room_id` |
| GET | `/api/reservations/{id}` | Get a reservation |
| POST | `/api/reservations` | Create a reservation |
| PUT | `/api/reservations/{id}` | Update a reservation |
| DELETE | `/api/reservations/{id}` | Cancel a reservation |

### Create a reservation

`POST /api/reservations`

```json
{
  "room_id": 1,
  "title": "Java laboratory",
  "organizer": "Jan Kowalski",
  "attendees": 20,
  "date": "2027-02-15",
  "start_time": "10:00",
  "end_time": "12:00"
}
```

Response `201 Created`:

```json
{
  "id": 7,
  "room_id": 1,
  "room_name": "A101",
  "title": "Java laboratory",
  "organizer": "Jan Kowalski",
  "attendees": 20,
  "date": "2027-02-15",
  "start_time": "10:00:00",
  "end_time": "12:00:00"
}
```

Sending the same request again returns `409 Conflict`:

```json
{
  "detail": "Room A101 is taken from 10:00 to 12:00 (Java laboratory)"
}
```

### List rooms in one building

```
GET /api/rooms?building=Building%20A
```

### Find free rooms

```
GET /api/rooms/available?date=2027-02-15&start_time=10:00&end_time=12:00&people=20&projector=true
```

### Error codes

| Code | Meaning |
|---|---|
| 404 | The room or reservation does not exist |
| 409 | The room is taken, the room name exists or the room has upcoming reservations |
| 422 | The submitted data is not valid |

## Screenshots

### Schedule filtered by building and organizer

![Room A101 with one matching lecture and another occupied slot](docs/screenshots/filters.png)

### Conflicting reservation

![Conflicting reservation](docs/screenshots/conflict.png)

### Finding a free room

![Finding a free room](docs/screenshots/search.png)

### Managing rooms

![Managing rooms](docs/screenshots/rooms.png)

### Mobile layout

![Mobile layout](docs/screenshots/mobile.png)

## Third-party resources

The interface uses the [Overpass](https://overpassfont.org/) typeface under the [SIL Open Font License](app/static/fonts/LICENSE).
