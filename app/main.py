"""OpsPilot FastAPI application factory."""

from fastapi import FastAPI

from app.api.routes import router
from app.config import get_settings
from app.utils.logger import configure_logging


def create_app() -> FastAPI:
    settings = get_settings()
    configure_logging(settings.log_level)
    application = FastAPI(
        title=settings.app_name,
        description="Tested agentic assistant for enterprise support tickets",
        version="0.1.0",
    )
    application.include_router(router)
    return application


app = create_app()
