from core.config import get_settings


def test_default_database_configuration_is_postgresql() -> None:
    get_settings.cache_clear()

    assert get_settings().database_url.startswith("postgresql+psycopg://")
