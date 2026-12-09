from datetime import date
import re

import bcrypt
from flask import Blueprint, jsonify, request, session

from app import _db
from app.models.user import Category, Profile, User

auth_bp = Blueprint("auth", __name__, url_prefix="/api")

EMAIL_RE = re.compile(r"^[^\s@]+@[^\s@]+\.[^\s@]+$")
ALLOWED_CATEGORIES = {"Student", "Employee", "Athlete", "Individual"}


def public_user(user):
    profile = user.profile
    return {
        "id": user.id,
        "fullName": user.full_name,
        "email": user.email,
        "categories": [category.name for category in user.categories],
        "profile": {
            "dateOfBirth": profile.date_of_birth.isoformat() if profile and profile.date_of_birth else None,
            "timezone": profile.timezone if profile else "UTC",
            "primaryGoal": profile.primary_goal if profile else None,
        } if profile else {"dateOfBirth": None, "timezone": "UTC", "primaryGoal": None},
    }


def login_required(view):
    def wrapped(*args, **kwargs):
        user_id = session.get("user_id")
        if not user_id:
            return jsonify({"error": "Authentication required."}), 401
        user = _db.session.get(User, user_id)
        if not user or not user.is_active:
            session.clear()
            return jsonify({"error": "Session is no longer valid."}), 401
        return view(*args, user=user, **kwargs)
    wrapped.__name__ = view.__name__
    return wrapped


def validate_payload(payload):
    full_name = str(payload.get("fullName", "")).strip()
    email = str(payload.get("email", "")).strip().lower()
    password = str(payload.get("password", ""))

    if len(full_name) < 2 or len(full_name) > 150:
        return None, "Full name must be between 2 and 150 characters.", 400
    if not EMAIL_RE.match(email) or len(email) > 255:
        return None, "Enter a valid email address.", 400
    if len(password) < 8:
        return None, "Password must be at least 8 characters.", 400

    categories = payload.get("categories", [])
    if not isinstance(categories, list):
        return None, "Categories must be a list.", 400
    categories = list(dict.fromkeys(str(category) for category in categories))
    if not categories:
        return None, "Select at least one category.", 400
    unknown = set(categories) - ALLOWED_CATEGORIES
    if unknown:
        return None, "One or more categories are invalid.", 400

    return {"fullName": full_name, "email": email, "password": password, "categories": categories}, None, None


@auth_bp.get("/categories")
def categories():
    rows = Category.query.order_by(Category.id).all()
    return jsonify({"categories": [row.name for row in rows]})


@auth_bp.post("/auth/register")
def register():
    payload = request.get_json(silent=True)
    if not payload:
        return jsonify({"error": "A JSON request body is required."}), 400

    data, error, status = validate_payload(payload)
    if error:
        return jsonify({"error": error}), status

    if User.query.filter_by(email=data["email"]).first():
        return jsonify({"error": "An account with this email already exists."}), 409

    try:
        password_hash = bcrypt.hashpw(data["password"].encode("utf-8"), bcrypt.gensalt()).decode("utf-8")
        user = User(email=data["email"], password_hash=password_hash, full_name=data["fullName"])
        user.profile = Profile(timezone="UTC")

        selected = Category.query.filter(Category.name.in_(data["categories"])).all()
        if len(selected) != len(data["categories"]):
            return jsonify({"error": "One or more selected categories are unavailable."}), 400
        user.categories = selected

        _db.session.add(user)
        _db.session.commit()
        session.clear()
        session["user_id"] = user.id
        session.permanent = True
        return jsonify({"user": public_user(user)}), 201
    except Exception:
        _db.session.rollback()
        return jsonify({"error": "Registration could not be completed."}), 500


@auth_bp.post("/auth/login")
def login():
    payload = request.get_json(silent=True) or {}
    email = str(payload.get("email", "")).strip().lower()
    password = str(payload.get("password", ""))

    if not email or not password:
        return jsonify({"error": "Email and password are required."}), 400

    user = User.query.filter_by(email=email).first()
    if not user or not bcrypt.checkpw(password.encode("utf-8"), user.password_hash.encode("utf-8")):
        return jsonify({"error": "Invalid email or password."}), 401
    if not user.is_active:
        return jsonify({"error": "This account is inactive."}), 403

    session.clear()
    session["user_id"] = user.id
    session.permanent = True
    return jsonify({"user": public_user(user)})


@auth_bp.post("/auth/logout")
@login_required
def logout(user):
    session.clear()
    return jsonify({"message": "Logged out successfully."})


@auth_bp.get("/auth/me")
@login_required
def me(user):
    return jsonify({"user": public_user(user)})


@auth_bp.put("/profile")
@login_required
def update_profile(user):
    payload = request.get_json(silent=True)
    if not payload:
        return jsonify({"error": "A JSON request body is required."}), 400

    full_name = str(payload.get("fullName", user.full_name)).strip()
    timezone = str(payload.get("timezone", "UTC")).strip()
    primary_goal = str(payload.get("primaryGoal", "") or "").strip()
    categories = payload.get("categories")

    if len(full_name) < 2 or len(full_name) > 150:
        return jsonify({"error": "Full name must be between 2 and 150 characters."}), 400
    if len(timezone) > 64:
        return jsonify({"error": "Timezone is invalid."}), 400
    if len(primary_goal) > 255:
        return jsonify({"error": "Primary goal must be 255 characters or fewer."}), 400

    dob = payload.get("dateOfBirth")
    parsed_dob = None
    if dob:
        try:
            parsed_dob = date.fromisoformat(str(dob))
        except ValueError:
            return jsonify({"error": "Date of birth is invalid."}), 400

    if categories is not None:
        if not isinstance(categories, list) or not categories:
            return jsonify({"error": "Select at least one category."}), 400
        categories = list(dict.fromkeys(str(category) for category in categories))
        if set(categories) - ALLOWED_CATEGORIES:
            return jsonify({"error": "One or more categories are invalid."}), 400
        selected = Category.query.filter(Category.name.in_(categories)).all()
        if len(selected) != len(categories):
            return jsonify({"error": "One or more selected categories are unavailable."}), 400
        user.categories = selected

    user.full_name = full_name
    if not user.profile:
        user.profile = Profile()
    user.profile.date_of_birth = parsed_dob if dob else user.profile.date_of_birth
    user.profile.timezone = timezone
    user.profile.primary_goal = primary_goal or None

    try:
        _db.session.commit()
    except Exception:
        _db.session.rollback()
        return jsonify({"error": "Profile could not be updated."}), 500

    return jsonify({"user": public_user(user)})
