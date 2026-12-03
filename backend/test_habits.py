# Automated tests. Run with:  pytest
from datetime import date

import pytest
from fastapi.testclient import TestClient
from sqlmodel import Session, SQLModel, create_engine
from sqlmodel.pool import StaticPool

from main import app, get_session, get_today
from stats import calculate_streaks

ALICE = {"username": "alice", "email": "alice@example.com", "password": "test-pass-123"}
BOB = {"username": "bobby", "email": "bob@example.com", "password": "test-pass-456"}


@pytest.fixture(name="clock")
def clock_fixture():
    return {"today": date(2026, 12, 1)}


@pytest.fixture(name="guest")
def guest_fixture(clock):
    # ARRANGE: a separate, empty, in-memory test database for every test
    engine = create_engine(
        "sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool
    )
    SQLModel.metadata.create_all(engine)

    def get_test_session():
        with Session(engine) as session:
            yield session

    app.dependency_overrides[get_session] = get_test_session
    app.dependency_overrides[get_today] = lambda: clock["today"]
    yield TestClient(app)
    app.dependency_overrides.clear()


@pytest.fixture(name="client")
def client_fixture(guest):
    assert guest.post("/api/auth/register", json=ALICE).status_code == 201
    return guest


def test_habits_are_protected(guest):
    assert guest.get("/api/habits").status_code == 401
    assert guest.get("/api/profile").status_code == 401


def test_register_logout_login(client):
    assert client.post("/api/auth/register", json=ALICE).status_code == 409
    assert client.post("/api/auth/logout").status_code == 204
    assert client.get("/api/habits").status_code == 401
    wrong = {"email": ALICE["email"], "password": "wrong-pass"}
    assert client.post("/api/auth/login", json=wrong).status_code == 401
    assert client.post("/api/auth/login", json=ALICE).status_code == 200
    assert client.get("/api/habits").status_code == 200


def test_register_rejects_short_password(guest):
    assert guest.post("/api/auth/register", json={**ALICE, "password": "short"}).status_code == 422


def test_list_is_empty_at_start(client):
    assert client.get("/api/habits").json() == []


def test_create_habit(client):
    response = client.post("/api/habits", json={"title": "Read", "difficulty": "medium"})
    assert response.status_code == 201
    assert response.json() == {"id": 1, "title": "Read", "difficulty": "medium", "done": False}


@pytest.mark.parametrize("body", [{"title": "x"}, {"title": "Read", "difficulty": "insane"}])
def test_create_rejects_bad_input(client, body):
    assert client.post("/api/habits", json=body).status_code == 422


def test_patch_changes_only_sent_fields(client):
    client.post("/api/habits", json={"title": "Read", "difficulty": "easy"})
    body = client.patch("/api/habits/1", json={"done": True}).json()
    assert body["done"] is True
    assert body["title"] == "Read"


def test_missing_habit_returns_404(client):
    assert client.get("/api/habits/999").status_code == 404
    assert client.patch("/api/habits/999", json={"done": True}).status_code == 404


def test_daily_reset_xp_streak_and_delete(client, clock):
    client.post("/api/habits", json={"title": "Read", "difficulty": "medium"})
    client.patch("/api/habits/1", json={"done": True})
    client.patch("/api/habits/1", json={"done": True})  # twice: XP is counted once
    client.patch("/api/habits/1", json={"difficulty": "hard"})

    clock["today"] = date(2026, 12, 2)  # next day
    assert client.get("/api/habits/1").json()["done"] is False
    client.patch("/api/habits/1", json={"done": True})

    assert client.delete("/api/habits/1").status_code == 204
    assert client.get("/api/habits/1").status_code == 404
    stats = client.get("/api/profile").json()["stats"]
    assert stats["totalXp"] == 50  # 20 (medium) + 30 (hard)
    assert stats["streak"] == 2


def test_user_cannot_touch_other_users_habits(client):
    client.post("/api/habits", json={"title": "Secret", "difficulty": "easy"})
    client.post("/api/auth/logout")
    client.post("/api/auth/register", json=BOB)
    assert client.get("/api/habits").json() == []
    assert client.patch("/api/habits/1", json={"title": "Hacked"}).status_code == 404
    assert client.delete("/api/habits/1").status_code == 404


def test_streak_calculation():
    today = date(2026, 12, 3)
    assert calculate_streaks(set(), today) == (0, 0)
    assert calculate_streaks({date(2026, 12, 1), date(2026, 12, 2)}, today) == (2, 2)
    assert calculate_streaks({date(2026, 11, 29), date(2026, 11, 30), date(2026, 12, 1)}, today) == (0, 3)
