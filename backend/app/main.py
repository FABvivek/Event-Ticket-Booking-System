from fastapi import FastAPI

from app.config import get_settings
from app.routers.auth import router as auth_router


def create_app() -> FastAPI:
    """Create and configure the FastAPI application instance."""
    settings = get_settings()
    application = FastAPI(title=settings.app_name, debug=settings.debug)
    application.include_router(auth_router)
    return application


app = create_app()
