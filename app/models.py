import datetime as dt

from sqlalchemy import ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class Room(Base):
    __tablename__ = "rooms"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(40), unique=True)
    building: Mapped[str] = mapped_column(String(60))
    capacity: Mapped[int]
    has_projector: Mapped[bool] = mapped_column(default=False)
    has_computers: Mapped[bool] = mapped_column(default=False)

    reservations: Mapped[list["Reservation"]] = relationship(
        back_populates="room", cascade="all, delete-orphan"
    )


class Reservation(Base):
    __tablename__ = "reservations"

    id: Mapped[int] = mapped_column(primary_key=True)
    room_id: Mapped[int] = mapped_column(ForeignKey("rooms.id"), index=True)
    title: Mapped[str] = mapped_column(String(80))
    organizer: Mapped[str] = mapped_column(String(80))
    attendees: Mapped[int]
    date: Mapped[dt.date] = mapped_column(index=True)
    start_time: Mapped[dt.time]
    end_time: Mapped[dt.time]

    room: Mapped[Room] = relationship(back_populates="reservations")

    @property
    def room_name(self) -> str:
        return self.room.name
