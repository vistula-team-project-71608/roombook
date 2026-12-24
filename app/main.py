from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles

from app.database import Base, SessionLocal, engine
from app.routers import reservations, rooms
from app.seed import seed_demo_data

STATIC_DIR = Path(__file__).parent / "static"


@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(engine)
    with SessionLocal() as db:
        seed_demo_data(db)
    yield


app = FastAPI(title="RoomBook API", version="1.0.0", lifespan=lifespan)


@app.exception_handler(RequestValidationError)
def handle_validation_error(request: Request, error: RequestValidationError):
    first = error.errors()[0]
    message = first["msg"].removeprefix("Value error, ")
    field = first["loc"][-1]
    if first["type"] != "value_error":
        message = f"{field}: {message}"
    return JSONResponse(status_code=422, content={"detail": message})


app.include_router(rooms.router)
app.include_router(reservations.router)
app.mount("/", StaticFiles(directory=STATIC_DIR, html=True), name="static")
