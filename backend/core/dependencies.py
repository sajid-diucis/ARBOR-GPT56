from core.config import Settings, get_settings
from core.database import get_session_factory


def get_application_settings() -> Settings:
    return get_settings()


def get_database_session():
    with get_session_factory()() as session:
        yield session
