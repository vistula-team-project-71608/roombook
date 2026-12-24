import datetime as dt
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Reservation, Room
from app.schemas import AvailabilityQuery, RoomIn, RoomOut

router = APIRouter(prefix="/api/rooms", tags=["Rooms"])


def find_room(db: Session, room_id: int) -> Room:
    room = db.get(Room, room_id)
    if room is None:
        raise HTTPException(404, "Room not found")
    return room


def check_name_is_free(db: Session, name: str, ignored_id: int | None = None) -> None:
    query = select(Room).where(func.lower(Room.name) == name.lower())
    existing = db.scalars(query).first()
    if existing is not None and existing.id != ignored_id:
        raise HTTPException(409, f"Room {existing.name} already exists")


def upcoming_reservations(room_id: int):
    return select(Reservation).where(
        Reservation.room_id == room_id, Reservation.date >= dt.date.today()
    )


@router.get("", response_model=list[RoomOut])
def list_rooms(building: str | None = None, db: Session = Depends(get_db)):
    query = select(Room).order_by(Room.name)
    if building is not None:
        query = query.where(func.lower(Room.building) == building.strip().lower())
    return db.scalars(query).all()


@router.get("/available", response_model=list[RoomOut])
def list_available_rooms(
    search: Annotated[AvailabilityQuery, Query()], db: Session = Depends(get_db)
):
    occupied = select(Reservation.room_id).where(
        Reservation.date == search.date,
        Reservation.start_time < search.end_time,
        Reservation.end_time > search.start_time,
    )
    query = select(Room).where(
        Room.capacity >= search.people, Room.id.not_in(occupied)
    )
    if search.projector:
        query = query.where(Room.has_projector)
    if search.computers:
        query = query.where(Room.has_computers)
    return db.scalars(query.order_by(Room.capacity, Room.name)).all()


@router.get("/{room_id}", response_model=RoomOut)
def get_room(room_id: int, db: Session = Depends(get_db)):
    return find_room(db, room_id)


@router.post("", response_model=RoomOut, status_code=201)
def create_room(data: RoomIn, db: Session = Depends(get_db)):
    check_name_is_free(db, data.name)
    room = Room(**data.model_dump())
    db.add(room)
    db.commit()
    return room


@router.put("/{room_id}", response_model=RoomOut)
def update_room(room_id: int, data: RoomIn, db: Session = Depends(get_db)):
    room = find_room(db, room_id)
    check_name_is_free(db, data.name, ignored_id=room_id)
    too_large = upcoming_reservations(room_id).where(
        Reservation.attendees > data.capacity
    )
    if db.scalars(too_large).first() is not None:
        raise HTTPException(
            409, "An upcoming reservation has more people than this capacity"
        )
    for field, value in data.model_dump().items():
        setattr(room, field, value)
    db.commit()
    return room


@router.delete("/{room_id}", status_code=204)
def delete_room(room_id: int, db: Session = Depends(get_db)):
    room = find_room(db, room_id)
    if db.scalars(upcoming_reservations(room_id)).first() is not None:
        raise HTTPException(
            409, "Cancel the upcoming reservations of this room before deleting it"
        )
    db.delete(room)
    db.commit()
