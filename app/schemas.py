import datetime as dt

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

OPENING_TIME = dt.time(8, 0)
CLOSING_TIME = dt.time(20, 0)
SLOT_MINUTES = 15


class TimeRange(BaseModel):
    date: dt.date
    start_time: dt.time
    end_time: dt.time

    @field_validator("start_time", "end_time")
    @classmethod
    def check_slot(cls, value: dt.time) -> dt.time:
        if value.tzinfo is not None:
            raise ValueError("Use local time without a time zone")
        if value.second or value.microsecond or value.minute % SLOT_MINUTES:
            raise ValueError("Times must be in 15-minute steps")
        if not OPENING_TIME <= value <= CLOSING_TIME:
            raise ValueError("Rooms are open from 08:00 to 20:00")
        return value

    @model_validator(mode="after")
    def check_order(self):
        if self.start_time >= self.end_time:
            raise ValueError("End time must be later than start time")
        return self


class RoomIn(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    name: str = Field(min_length=1, max_length=40)
    building: str = Field(min_length=1, max_length=60)
    capacity: int = Field(ge=1, le=500)
    has_projector: bool = False
    has_computers: bool = False


class RoomOut(RoomIn):
    model_config = ConfigDict(from_attributes=True)

    id: int


class ReservationIn(TimeRange):
    model_config = ConfigDict(str_strip_whitespace=True)

    room_id: int
    title: str = Field(min_length=1, max_length=80)
    organizer: str = Field(min_length=1, max_length=80)
    attendees: int = Field(ge=1, le=500)


class ReservationOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    room_id: int
    room_name: str
    title: str
    organizer: str
    attendees: int
    date: dt.date
    start_time: dt.time
    end_time: dt.time


class AvailabilityQuery(TimeRange):
    people: int = Field(default=1, ge=1, le=500)
    projector: bool = False
    computers: bool = False
