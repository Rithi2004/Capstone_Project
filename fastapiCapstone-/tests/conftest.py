from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import Engine, create_engine
from sqlalchemy.orm import Session, sessionmaker

from app.db import database
from app.db.database import Base, get_session
from app.main import app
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


@pytest.fixture
def test_client(sqlite_engine: Engine):
	factory = sessionmaker(bind=sqlite_engine, expire_on_commit=False)

	def override_get_session() -> Iterator[Session]:
		session = factory()
		try:
			yield session
			session.commit()
		except Exception:
			session.rollback()
			raise
		finally:
			session.close()

	app.dependency_overrides[get_session] = override_get_session
	try:
		with TestClient(app) as client:
			yield client
	finally:
		app.dependency_overrides.clear()
