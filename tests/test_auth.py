import os

os.environ.setdefault("DATABASE_URL", "sqlite:///:memory:")
os.environ.setdefault("JWT_SECRET_KEY", "test-secret-key-for-auth-tests-only")

from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from recommender.database.base import Base
from recommender.database.connection import get_db
from recommender.database.models import User
from recommender.main import app


def _create_test_client():
    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    TestingSessionLocal = sessionmaker(
        autocommit=False,
        autoflush=False,
        bind=engine,
    )
    Base.metadata.create_all(bind=engine)

    def override_get_db():
        db = TestingSessionLocal()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db
    client = TestClient(app)
    return client, TestingSessionLocal, engine


def test_register_and_login_with_json_and_form():
    client, _, engine = _create_test_client()
    try:
        register_res = client.post(
            "/auth/register",
            json={
                "username": "  alice_dev  ",
                "email": "Alice@Example.com",
                "password": "strongpassword123",
            },
        )
        assert register_res.status_code == 201
        user_data = register_res.json()
        assert user_data["username"] == "alice_dev"
        assert user_data["email"] == "alice@example.com"

        # Login with JSON payload (including whitespace & mixed case)
        json_login = client.post(
            "/auth/login",
            json={
                "email": "  ALICE@example.com  ",
                "password": "strongpassword123",
            },
        )
        assert json_login.status_code == 200
        token = json_login.json()["access_token"]
        assert token

        # Login with OAuth2 form-encoded payload
        form_login = client.post(
            "/auth/login",
            data={
                "username": "alice@example.com",
                "password": "strongpassword123",
            },
        )
        assert form_login.status_code == 200
        assert form_login.json()["access_token"]

        # Verify /auth/me with Bearer token
        me_res = client.get(
            "/auth/me",
            headers={"Authorization": f"Bearer {token}"},
        )
        assert me_res.status_code == 200
        assert me_res.json()["email"] == "alice@example.com"
    finally:
        app.dependency_overrides.clear()
        engine.dispose()


def test_login_invalid_password_and_corrupt_hash_return_401():
    client, SessionLocal, engine = _create_test_client()
    try:
        client.post(
            "/auth/register",
            json={
                "username": "bob_dev",
                "email": "bob@example.com",
                "password": "strongpassword123",
            },
        )

        bad_pw = client.post(
            "/auth/login",
            json={"email": "bob@example.com", "password": "wrongpassword"},
        )
        assert bad_pw.status_code == 401

        # Simulate a malformed stored hash
        with SessionLocal() as db:
            user = db.query(User).filter(User.email == "bob@example.com").one()
            user.password_hash = "not-a-valid-argon2-hash"
            db.commit()

        corrupt_res = client.post(
            "/auth/login",
            json={"email": "bob@example.com", "password": "strongpassword123"},
        )
        assert corrupt_res.status_code == 401
    finally:
        app.dependency_overrides.clear()
        engine.dispose()


def test_auth_me_rejects_invalid_token():
    client, _, engine = _create_test_client()
    try:
        res = client.get(
            "/auth/me",
            headers={"Authorization": "Bearer invalid.jwt.token"},
        )
        assert res.status_code == 401
    finally:
        app.dependency_overrides.clear()
        engine.dispose()
