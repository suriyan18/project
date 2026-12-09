import pytest

from app import create_app, _db


@pytest.fixture()
def app():
    app = create_app({"TESTING": True, "SECRET_KEY": "test-secret", "SQLALCHEMY_DATABASE_URI": "sqlite:///:memory:"})
    with app.app_context():
        _db.create_all()
        from app.models.user import Category, Profile, User
        categories = Category.query.all()
        user = User(email="physical@example.com", password_hash="$2b$12$unused", full_name="Physical User", categories=[categories[2], categories[3]], profile=Profile(timezone="UTC"))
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
        user_id = User.query.filter_by(email="physical@example.com").first().id
    with client.session_transaction() as session:
        session["user_id"] = user_id
    return client


def test_activity_create_edit_delete_and_pace(client):
    response = client.post("/api/physical/activities", json={"activityType":"Running","activityDate":"2026-12-08","durationMinutes":30,"distanceKm":5,"calories":320,"intensity":"High","notes":"Test run"})
    assert response.status_code == 200
    assert response.get_json()["paceMinutesPerKm"] == 6.0

    history = client.get("/api/physical/activities")
    entry = history.get_json()["entries"][0]

    updated = client.post("/api/physical/activities", json={"id":entry["id"],"activityType":"Running","activityDate":"2026-12-08","durationMinutes":40,"distanceKm":8,"calories":450,"intensity":"High","notes":"Updated run"})
    assert updated.status_code == 200
    assert updated.get_json()["paceMinutesPerKm"] == 5.0

    deleted = client.delete(f"/api/physical/activities/{entry['id']}")
    assert deleted.status_code == 200


def test_cricket_profile_calculations_edit_delete(client):
    profile = client.post("/api/physical/cricket/profile", json={"role":"All-rounder","battingStyle":"Right-handed","bowlingStyle":"Right-arm medium"})
    assert profile.status_code == 200

    match = client.post("/api/physical/cricket/matches", json={"matchDate":"2026-12-08","opponent":"Test XI","format":"T20","runs":75,"balls":50,"fours":8,"sixes":3,"overs":4,"runsConceded":28,"wickets":2})
    assert match.status_code == 200
    payload = match.get_json()
    assert payload["strikeRate"] == 150.0
    assert payload["economyRate"] == 7.0

    history = client.get("/api/physical/cricket/matches")
    entry = history.get_json()["entries"][0]

    updated = client.post("/api/physical/cricket/matches", json={"id":entry["id"],"matchDate":"2026-12-08","opponent":"Test XI","format":"T20","runs":100,"balls":50,"fours":10,"sixes":5,"overs":4,"runsConceded":20,"wickets":3})
    assert updated.status_code == 200
    assert updated.get_json()["strikeRate"] == 200.0
    assert updated.get_json()["economyRate"] == 5.0

    deleted = client.delete(f"/api/physical/cricket/matches/{entry['id']}")
    assert deleted.status_code == 200


def test_category_privacy_and_validation(app):
    client = app.test_client()
    assert client.post("/api/physical/activities", json={}).status_code == 401

    with app.app_context():
        from app.models.user import User
        user_id = User.query.filter_by(email="physical@example.com").first().id
    with client.session_transaction() as session:
        session["user_id"] = user_id

    invalid = client.post("/api/physical/activities", json={"activityType":"Running","activityDate":"2026-12-08","durationMinutes":30,"distanceKm":0})
    assert invalid.status_code == 400

    forbidden = client.get("/api/dashboard/student")
    assert forbidden.status_code == 403
