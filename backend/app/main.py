from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import inspect, text

from app import database
from app.config import get_settings
from app.models.booking import Booking  # noqa: F401
from app.models.event import Event  # noqa: F401
from app.models.user import User  # noqa: F401
from app.routers.auth import router as auth_router
from app.routers.bookings import router as bookings_router
from app.routers.events import router as events_router


def _ensure_event_deleted_at_column() -> None:
    """Add events.deleted_at on pre-existing databases created before soft delete."""
    inspector = inspect(database.engine)
    if not inspector.has_table("events"):
        return
    column_names = {col["name"] for col in inspector.get_columns("events")}
    if "deleted_at" not in column_names:
        with database.engine.begin() as conn:
            conn.execute(
                text("ALTER TABLE events ADD COLUMN deleted_at DATETIME NULL")
            )


@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncIterator[None]:
    """Ensure database tables and required columns exist on startup."""
    database.Base.metadata.create_all(bind=database.engine)
    _ensure_event_deleted_at_column()
    yield


def create_app() -> FastAPI:
    """Create and configure the FastAPI application instance."""
    settings = get_settings()
    application = FastAPI(
        title=settings.app_name,
        debug=settings.debug,
        lifespan=lifespan,
    )
    application.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins_list,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    application.include_router(auth_router)
    application.include_router(events_router)
    application.include_router(bookings_router)
    return application


app = create_app()
