import pytest

from app import create_app, _db


@pytest.fixture()
def app():
    app = create_app({"TESTING": True, "SECRET_KEY": "test-secret", "SQLALCHEMY_DATABASE_URI": "sqlite:///:memory:", "SESSION_COOKIE_SECURE": False})

    with app.app_context():
        _db.create_all()
        from app.models.user import Category, Profile, User
        categories = Category.query.all()
        user = User(email="dashboard@example.com", password_hash="$2b$12$unused", full_name="Dashboard User", is_active=True, categories=categories, profile=Profile(timezone="UTC", primary_goal="Improve daily consistency"))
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
        user = User.query.filter_by(email="dashboard@example.com").first()
        user_id = user.id

    with client.session_transaction() as session:
        session["user_id"] = user_id
    return client


@pytest.mark.parametrize("category", ["student", "employee", "athlete", "individual"])
def test_all_selected_dashboard_routes(client, category):
    response = client.get(f"/api/dashboard/{category}")
    assert response.status_code == 200
    payload = response.get_json()
    assert payload["category"].lower() == category
    assert "summary" in payload
    assert "checkIns" in payload
    assert "habits" in payload
    assert "activities" in payload
    assert "sports" in payload
    assert "goals" in payload


def test_unauthorized_dashboard_category(app):
    client = app.test_client()
    with app.app_context():
        from app.models.user import User
        user = User.query.filter_by(email="dashboard@example.com").first()
        user.categories = user.categories[:1]
        _db.session.commit()
        user_id = user.id

    with client.session_transaction() as session:
        session["user_id"] = user_id

    response = client.get("/api/dashboard/athlete")
    assert response.status_code == 403


def test_dashboard_requires_authentication(app):
    response = app.test_client().get("/api/dashboard/student")
    assert response.status_code == 401
