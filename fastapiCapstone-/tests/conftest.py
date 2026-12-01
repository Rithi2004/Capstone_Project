from collections.abc import Iterator

import pytest
from sqlalchemy import Engine, create_engine
from sqlalchemy.orm import Session, sessionmaker

from app.db import database
from app.db.database import Base
from app.db import models  # noqa: F401


@pytest.fixture
def sqlite_engine(tmp_path) -> Iterator[Engine]:
	engine = create_engine(
		f"sqlite:///{tmp_path / 'test.db'}",
		connect_args={"check_same_thread": False},
	)
	Base.metadata.create_all(bind=engine)
	yield engine
	engine.dispose()


@pytest.fixture
def sql_session_factory(sqlite_engine: Engine, monkeypatch) -> sessionmaker[Session]:
	factory = sessionmaker(bind=sqlite_engine, expire_on_commit=False)
	monkeypatch.setattr(database, "SessionLocal", factory)
	return factory
