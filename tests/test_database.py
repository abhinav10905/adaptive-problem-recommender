
from sqlalchemy import create_engine, inspect
from sqlalchemy.orm import sessionmaker

from recommender.database.base import Base
from recommender.database import models


def test_database_tables_can_be_created():
    """Check that all database tables can be created."""

    engine = create_engine("sqlite:///:memory:")

    Base.metadata.create_all(bind=engine)

    inspector = inspect(engine)
    tables = inspector.get_table_names()

    assert "users" in tables
    assert "platform_accounts" in tables
    assert "user_preferences" in tables

    engine.dispose()


def test_database_session_works():
    """Check that a database session can be opened."""

    engine = create_engine("sqlite:///:memory:")

    Base.metadata.create_all(bind=engine)

    TestingSessionLocal = sessionmaker(
        autocommit=False,
        autoflush=False,
        bind=engine
    )

    session = TestingSessionLocal()

    assert session is not None

    session.close()
    engine.dispose()
