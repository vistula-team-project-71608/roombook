import datetime as dt

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.database import Base, get_db
from app.main import app

TOMORROW = (dt.date.today() + dt.timedelta(days=1)).isoformat()


@pytest.fixture
def client():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    session_factory = sessionmaker(bind=engine)

    def get_test_db():
        with session_factory() as db:
            yield db

    app.dependency_overrides[get_db] = get_test_db
    yield TestClient(app)
    app.dependency_overrides.clear()


@pytest.fixture
def room(client):
    return add_room(client, "A101", 30, has_projector=True)


def add_room(client, name, capacity, **extra):
    data = {"name": name, "building": "Building A", "capacity": capacity, **extra}
    response = client.post("/api/rooms", json=data)
    assert response.status_code == 201
    return response.json()


def booking(room, start="10:00", end="12:00", **extra):
    return {
        "room_id": room["id"],
        "title": "Java laboratory",
        "organizer": "Jan Kowalski",
        "attendees": 20,
        "date": TOMORROW,
        "start_time": start,
        "end_time": end,
        **extra,
    }


def test_room_crud(client, room):
    url = f"/api/rooms/{room['id']}"
    changed = {"name": "A102", "building": "Building A", "capacity": 45}

    assert client.get(url).json()["name"] == "A101"
    assert client.put(url, json=changed).json()["capacity"] == 45
    assert client.delete(url).status_code == 204
    assert client.get(url).status_code == 404


def test_room_name_must_be_unique(client, room):
    data = {"name": "a101", "building": "Building B", "capacity": 10}
    assert client.post("/api/rooms", json=data).status_code == 409


def test_rooms_are_filtered_by_building(client, room):
    response = client.post(
        "/api/rooms",
        json={"name": "B200", "building": "Building B", "capacity": 50},
    )
    assert response.status_code == 201

    def names(**params):
        rooms = client.get("/api/rooms", params=params).json()
        return [item["name"] for item in rooms]

    assert names() == ["A101", "B200"]
    assert names(building="Building B") == ["B200"]
    assert names(building="building b") == ["B200"]
    assert names(building="Library") == []


def test_reservation_crud(client, room):
    created = client.post("/api/reservations", json=booking(room))
    assert created.status_code == 201
    url = f"/api/reservations/{created.json()['id']}"

    updated = client.put(url, json=booking(room, "11:00", "13:00"))
    assert updated.status_code == 200
    assert updated.json()["start_time"] == "11:00:00"

    assert client.delete(url).status_code == 204
    assert client.get(url).status_code == 404


@pytest.mark.parametrize(
    "start, end, status",
    [
        ("09:00", "10:00", 201),
        ("12:00", "13:00", 201),
        ("09:00", "10:15", 409),
        ("10:30", "11:30", 409),
        ("09:00", "13:00", 409),
    ],
)
def test_overlapping_reservations(client, room, start, end, status):
    client.post("/api/reservations", json=booking(room))
    response = client.post("/api/reservations", json=booking(room, start, end))
    assert response.status_code == status


@pytest.mark.parametrize(
    "changes",
    [
        {"attendees": 31},
        {"title": "   "},
        {"date": "2020-01-01"},
        {"start_time": "12:00", "end_time": "10:00"},
        {"start_time": "07:00"},
        {"start_time": "10:07"},
        {"start_time": "10:00Z"},
    ],
)
def test_invalid_reservations_are_rejected(client, room, changes):
    response = client.post("/api/reservations", json=booking(room, **changes))
    assert response.status_code == 422
    assert isinstance(response.json()["detail"], str)


def test_reservations_are_filtered_by_date(client, room):
    client.post("/api/reservations", json=booking(room))
    same_day = client.get("/api/reservations", params={"date": TOMORROW})
    other_day = client.get("/api/reservations", params={"date": "2020-01-01"})
    assert len(same_day.json()) == 1
    assert other_day.json() == []


def test_available_rooms(client, room):
    add_room(client, "B200", 50)
    add_room(client, "C003", 8)
    client.post("/api/reservations", json=booking(room))

    def search(**changes):
        params = {
            "date": TOMORROW,
            "start_time": "10:00",
            "end_time": "11:00",
            "people": 20,
            **changes,
        }
        found = client.get("/api/rooms/available", params=params).json()
        return [item["name"] for item in found]

    assert search() == ["B200"]
    assert search(start_time="13:00", end_time="14:00") == ["A101", "B200"]
    assert search(start_time="13:00", end_time="14:00", projector=True) == ["A101"]


def test_room_with_upcoming_reservations_is_protected(client, room):
    client.post("/api/reservations", json=booking(room))
    url = f"/api/rooms/{room['id']}"
    smaller = {"name": "A101", "building": "Building A", "capacity": 5}
    assert client.delete(url).status_code == 409
    assert client.put(url, json=smaller).status_code == 409


def test_unknown_room_returns_404(client):
    response = client.post("/api/reservations", json=booking({"id": 999}))
    assert response.status_code == 404
