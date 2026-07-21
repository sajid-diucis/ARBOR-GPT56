from collections.abc import Generator

import pytest
from sqlalchemy import Engine, create_engine

from models.base import Base


@pytest.fixture()
def test_engine() -> Generator[Engine]:
    engine = create_engine("sqlite://")
    Base.metadata.create_all(engine)
    yield engine
    Base.metadata.drop_all(engine)
    engine.dispose()
