import pytest

from app import create_app, _db


@pytest.fixture()
def app():
    app = create_app({"TESTING": True, "SECRET_KEY": "test-secret", "SQLALCHEMY_DATABASE_URI": "sqlite:///:memory:", "SESSION_COOKIE_SECURE": False})

    with app.app_context():
        _db.create_all()
        from app.models.user import Category
        assert Category.query.count() == 4

    yield app

    with app.app_context():
        _db.drop_all()


@pytest.fixture()
def client(app):
    return app.test_client()


def test_register_login_profile_logout(client):
    registration = client.post("/api/auth/register", json={
        "fullName": "Test User",
        "email": "test@example.com",
        "password": "Password123",
        "categories": ["Student", "Athlete"],
    })
    assert registration.status_code == 201
    registered = registration.get_json()["user"]
    assert registered["fullName"] == "Test User"
    assert set(registered["categories"]) == {"Student", "Athlete"}

    assert client.post("/api/auth/logout", json={}).status_code == 200

    login = client.post("/api/auth/login", json={
        "email": "test@example.com",
        "password": "Password123",
    })
    assert login.status_code == 200

    me = client.get("/api/auth/me")
    assert me.status_code == 200

    profile = client.put("/api/profile", json={
        "fullName": "Test Updated",
        "timezone": "Asia/Kolkata",
        "dateOfBirth": "2002-04-15",
        "primaryGoal": "Improve focus",
        "categories": ["Employee", "Individual"],
    })
    assert profile.status_code == 200
    updated = profile.get_json()["user"]
    assert updated["fullName"] == "Test Updated"
    assert set(updated["categories"]) == {"Employee", "Individual"}

    assert client.post("/api/auth/logout", json={}).status_code == 200
    assert client.get("/api/auth/me").status_code == 401


def test_validation_and_duplicate_email(client):
    payload = {
        "fullName": "Test User",
        "email": "duplicate@example.com",
        "password": "Password123",
        "categories": ["Student"],
    }
    assert client.post("/api/auth/register", json=payload).status_code == 201

    duplicate = client.post("/api/auth/register", json=payload)
    assert duplicate.status_code == 409

    invalid = client.post("/api/auth/register", json={
        "fullName": "T",
        "email": "invalid",
        "password": "short",
        "categories": [],
    })
    assert invalid.status_code == 400


def test_protected_route_requires_session(client):
    assert client.get("/api/auth/me").status_code == 401
    assert client.put("/api/profile", json={}).status_code == 401


def test_seeded_categories_exist(app):
    from app.models.user import Category
    with app.app_context():
        for category in Category.query.all():
            assert category.name in ("Student", "Employee", "Athlete", "Individual")
        assert Category.query.count() == 4
