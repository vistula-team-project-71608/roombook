import datetime as dt
from threading import Lock

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Reservation
from app.routers.rooms import find_room
from app.schemas import ReservationIn, ReservationOut

router = APIRouter(prefix="/api/reservations", tags=["Reservations"])
booking_lock = Lock()


def find_reservation(db: Session, reservation_id: int) -> Reservation:
    reservation = db.get(Reservation, reservation_id)
    if reservation is None:
        raise HTTPException(404, "Reservation not found")
    return reservation


def check_rules(
    db: Session, data: ReservationIn, ignored_id: int | None = None
) -> None:
    room = find_room(db, data.room_id)
    if data.date < dt.date.today():
        raise HTTPException(422, "Choose today or a later date")
    if data.attendees > room.capacity:
        raise HTTPException(422, f"Room {room.name} has {room.capacity} seats")

    overlapping = select(Reservation).where(
        Reservation.room_id == data.room_id,
        Reservation.date == data.date,
        Reservation.start_time < data.end_time,
        Reservation.end_time > data.start_time,
    )
    if ignored_id is not None:
        overlapping = overlapping.where(Reservation.id != ignored_id)
    conflict = db.scalars(overlapping).first()
    if conflict is not None:
        raise HTTPException(
            409,
            f"Room {room.name} is taken from {conflict.start_time:%H:%M} "
            f"to {conflict.end_time:%H:%M} ({conflict.title})",
        )


@router.get("", response_model=list[ReservationOut])
def list_reservations(
    date: dt.date | None = None,
    room_id: int | None = None,
    db: Session = Depends(get_db),
):
    query = select(Reservation).order_by(Reservation.date, Reservation.start_time)
    if date is not None:
        query = query.where(Reservation.date == date)
    if room_id is not None:
        query = query.where(Reservation.room_id == room_id)
    return db.scalars(query).all()


@router.get("/{reservation_id}", response_model=ReservationOut)
def get_reservation(reservation_id: int, db: Session = Depends(get_db)):
    return find_reservation(db, reservation_id)


@router.post("", response_model=ReservationOut, status_code=201)
def create_reservation(data: ReservationIn, db: Session = Depends(get_db)):
    with booking_lock:
        check_rules(db, data)
        reservation = Reservation(**data.model_dump())
        db.add(reservation)
        db.commit()
    return reservation


@router.put("/{reservation_id}", response_model=ReservationOut)
def update_reservation(
    reservation_id: int, data: ReservationIn, db: Session = Depends(get_db)
):
    with booking_lock:
        reservation = find_reservation(db, reservation_id)
        check_rules(db, data, ignored_id=reservation_id)
        for field, value in data.model_dump().items():
            setattr(reservation, field, value)
        db.commit()
    return reservation


@router.delete("/{reservation_id}", status_code=204)
def delete_reservation(reservation_id: int, db: Session = Depends(get_db)):
    db.delete(find_reservation(db, reservation_id))
    db.commit()
