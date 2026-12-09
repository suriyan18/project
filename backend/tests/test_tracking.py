import pytest

from app import create_app, _db


@pytest.fixture()
def app():
    app = create_app({"TESTING": True, "SECRET_KEY": "test-secret", "SQLALCHEMY_DATABASE_URI": "sqlite:///:memory:", "SESSION_COOKIE_SECURE": False})
    with app.app_context():
        _db.create_all()
        from app.models.user import Category, Profile, User
        categories = Category.query.all()
        user = User(email="tracking@example.com", password_hash="$2b$12$unused", full_name="Tracking User", categories=categories, profile=Profile(timezone="UTC"))
        _db.session.add(user)
        _db.session.commit()
    yield app
    with app.app_context():
        _db.drop_all()


@pytest.fixture()
def client(app):
    client = app.test_client()
    with app.app_context():
        from app.models.user import User
        user_id = User.query.filter_by(email="tracking@example.com").first().id
    with client.session_transaction() as session:
        session["user_id"] = user_id
    return client


def test_habit_create_edit_delete(client):
    response = client.post("/api/tracking/habits", json={"habitDate":"2026-12-08","sleepHours":7.5,"sleepQuality":4,"hydrationLiters":2,"exerciseMinutes":30,"breaksCount":5,"energy":8,"concentration":7})
    assert response.status_code == 200

    history = client.get("/api/tracking/habits")
    assert history.status_code == 200
    entry = history.get_json()["entries"][0]
    assert entry["sleep_hours"] == 7.5

    update = client.post("/api/tracking/habits", json={"habitDate":"2026-12-08","sleepHours":8,"hydrationLiters":2.5})
    assert update.status_code == 200

    delete = client.delete(f"/api/tracking/habits/{entry['id']}")
    assert delete.status_code == 200


def test_checkin_create_edit_delete(client):
    response = client.post("/api/tracking/check-ins", json={"checkInDate":"2026-12-08","mood":8,"stress":3,"energy":7,"concentration":8,"notes":"Felt focused today."})
    assert response.status_code == 200

    history = client.get("/api/tracking/check-ins")
    assert history.status_code == 200
    entry = history.get_json()["entries"][0]
    assert entry["notes"] == "Felt focused today."

    update = client.post("/api/tracking/check-ins", json={"checkInDate":"2026-12-08","notes":"Updated journal entry."})
    assert update.status_code == 200

    delete = client.delete(f"/api/tracking/check-ins/{entry['id']}")
    assert delete.status_code == 200


def test_tracking_validation_and_privacy(app):
    client = app.test_client()
    assert client.get("/api/tracking/habits").status_code == 401

    with app.app_context():
        from app.models.user import User
        user_id = User.query.filter_by(email="tracking@example.com").first().id
    with client.session_transaction() as session:
        session["user_id"] = user_id

    invalid = client.post("/api/tracking/check-ins", json={"checkInDate":"2026-12-08","mood":99})
    assert invalid.status_code == 400


def test_habit_create_edit_delete(client):
    response = client.post("/api/tracking/habits", json={"habitDate":"2026-12-08","sleepHours":7.5,"sleepQuality":4,"hydrationLiters":2,"exerciseMinutes":30,"breaksCount":5,"energy":8,"concentration":7})
    assert response.status_code == 200

    history = client.get("/api/tracking/habits")
    assert history.status_code == 200
    entry = history.get_json()["entries"][0]
    assert entry["sleep_hours"] == 7.5

    update = client.post("/api/tracking/habits", json={"habitDate":"2026-12-08","sleepHours":8,"hydrationLiters":2.5})
    assert update.status_code == 200

    delete = client.delete(f"/api/tracking/habits/{entry['id']}")
    assert delete.status_code == 200


def test_checkin_create_edit_delete(client):
    response = client.post("/api/tracking/check-ins", json={"checkInDate":"2026-12-08","mood":8,"stress":3,"energy":7,"concentration":8,"notes":"Felt focused today."})
    assert response.status_code == 200

    history = client.get("/api/tracking/check-ins")
    assert history.status_code == 200
    entry = history.get_json()["entries"][0]
    assert entry["notes"] == "Felt focused today."

    update = client.post("/api/tracking/check-ins", json={"checkInDate":"2026-12-08","notes":"Updated journal entry."})
    assert update.status_code == 200

    delete = client.delete(f"/api/tracking/check-ins/{entry['id']}")
    assert delete.status_code == 200


def test_tracking_validation_and_privacy(app):
    client = app.test_client()
    assert client.get("/api/tracking/habits").status_code == 401

    with app.app_context():
        from app.models.user import User
        user_id = User.query.filter_by(email="tracking@example.com").first().id
    with client.session_transaction() as session:
        session["user_id"] = user_id

    invalid = client.post("/api/tracking/check-ins", json={"checkInDate":"2026-12-08","mood":99})
    assert invalid.status_code == 400

    with app.app_context():
        from app.models.user import Category
        categories = Category.query.all()
