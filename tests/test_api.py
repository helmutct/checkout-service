"""End-to-end API tests: register → login → /checkout.

Uses an isolated in-memory SQLite database so the test run is hermetic.
"""

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.database import Base, get_db
from app.main import app


@pytest.fixture
def client():
    """A TestClient backed by a fresh in-memory SQLite for each test.

    ``StaticPool`` keeps every session on the same connection, so all sessions
    see the same in-memory database (otherwise each new connection would see
    an empty database).
    """
    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    TestingSession = sessionmaker(bind=engine, autocommit=False, autoflush=False)
    # Ensure models register on ``Base.metadata`` before creating tables.
    from app import models  # noqa: F401

    Base.metadata.create_all(bind=engine)

    def _override_get_db():
        db = TestingSession()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = _override_get_db
    # The lifespan also calls ``init_db()`` on the real engine; that is a
    # no-op for the test suite (it just creates tables on the dev SQLite).
    with TestClient(app) as c:
        yield c

    app.dependency_overrides.clear()


def _auth_headers(client) -> dict:
    client.post("/auth/register", json={"email": "alice@example.com", "password": "supersecret"})
    token = client.post(
        "/auth/login", json={"email": "alice@example.com", "password": "supersecret"}
    ).json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


def test_health(client):
    assert client.get("/health").json() == {"status": "ok"}


def test_checkout_requires_auth(client):
    response = client.post(
        "/checkout",
        json={"items": [{"name": "Coffee", "unit_price": 4.99, "quantity": 3}]},
    )
    assert response.status_code == 401


def test_register_login_and_checkout(client):
    headers = _auth_headers(client)
    response = client.post(
        "/checkout",
        json={
            "items": [
                {"name": "Coffee", "unit_price": 50.0, "quantity": 2},
                {"name": "Pastry", "unit_price": 10.0, "quantity": 3},
            ]
        },
        headers=headers,
    )
    assert response.status_code == 200
    body = response.json()
    assert body == {"subtotal": 130.0, "taxes": 16.90, "discount": 13.0, "total": 133.90}


def test_login_rejects_bad_password(client):
    client.post("/auth/register", json={"email": "bob@example.com", "password": "rightpassword"})
    response = client.post(
        "/auth/login", json={"email": "bob@example.com", "password": "wrongpassword"}
    )
    assert response.status_code == 401


def test_register_rejects_duplicate(client):
    client.post("/auth/register", json={"email": "carol@example.com", "password": "supersecret"})
    response = client.post(
        "/auth/register", json={"email": "carol@example.com", "password": "supersecret"}
    )
    assert response.status_code == 409


def test_checkout_validates_input(client):
    headers = _auth_headers(client)
    # Empty items list.
    assert client.post("/checkout", json={"items": []}, headers=headers).status_code == 422
    # Negative unit_price.
    bad = {"items": [{"name": "Bad", "unit_price": -1, "quantity": 1}]}
    assert client.post("/checkout", json=bad, headers=headers).status_code == 422
