from datetime import date

from flask import Blueprint, jsonify, request
from sqlalchemy import text

from app import _db
from app.routes.auth import login_required

tracking_bp = Blueprint("tracking", __name__, url_prefix="/api/tracking")


def valid_date(value):
    try:
        parsed = date.fromisoformat(str(value))
    except (TypeError, ValueError):
        return None
    if parsed > date.today():
        return None
    return parsed


def optional_number(payload, key, minimum, maximum):
    value = payload.get(key)
    if value in (None, ""):
        return None, None
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None, f"{key} must be a number."
    if number < minimum or number > maximum:
        return None, f"{key} must be between {minimum} and {maximum}."
    return number, None


@tracking_bp.get("/habits")
@login_required
def habit_history(user):
    try:
        with _db.engine.connect() as connection:
            rows = connection.execute(text("""
                SELECT id, habit_date, sleep_hours, sleep_quality, hydration_liters,
                       exercise_minutes, breaks_count, energy, concentration
                FROM habits WHERE user_id = :user_id
                ORDER BY habit_date DESC LIMIT 90
            """), {"user_id": user.id}).fetchall()
    except Exception:
        return jsonify({"error": "Habit history could not be loaded."}), 503

    return jsonify({"entries": [
        {key: (value.isoformat() if hasattr(value, "isoformat") else value) for key, value in row._mapping.items()}
        for row in rows
    ]})


@tracking_bp.post("/habits")
@login_required
def save_habit(user):
    payload = request.get_json(silent=True) or {}
    entry_date = valid_date(payload.get("habitDate"))
    if not entry_date:
        return jsonify({"error": "Enter a valid date that is not in the future."}), 400

    sleep, error = optional_number(payload, "sleepHours", 0, 24)
    if error:
        return jsonify({"error": error}), 400
    hydration, error = optional_number(payload, "hydrationLiters", 0, 20)
    if error:
        return jsonify({"error": error}), 400
    exercise, error = optional_number(payload, "exerciseMinutes", 0, 1440)
    if error:
        return jsonify({"error": error}), 400
    breaks, error = optional_number(payload, "breaksCount", 0, 100)
    if error:
        return jsonify({"error": error}), 400

    quality, error = optional_number(payload, "sleepQuality", 1, 5)
    if error:
        return jsonify({"error": error}), 400
    energy, error = optional_number(payload, "energy", 1, 10)
    if error:
        return jsonify({"error": error}), 400
    concentration, error = optional_number(payload, "concentration", 1, 10)
    if error:
        return jsonify({"error": error}), 400

    if all(value is None for value in (sleep, quality, hydration, exercise, breaks, energy, concentration)):
        return jsonify({"error": "Add at least one habit measurement."}), 400

    try:
        values = {
            "user_id": user.id, "habit_date": entry_date, "sleep_hours": sleep,
            "sleep_quality": quality, "hydration_liters": hydration,
            "exercise_minutes": exercise, "breaks_count": breaks,
            "energy": energy, "concentration": concentration,
        }
        with _db.engine.begin() as connection:
            existing = connection.execute(text("SELECT id FROM habits WHERE user_id = :user_id AND habit_date = :habit_date"), values).scalar()
            if existing:
                connection.execute(text("""
                    UPDATE habits SET sleep_hours = :sleep_hours, sleep_quality = :sleep_quality,
                        hydration_liters = :hydration_liters, exercise_minutes = :exercise_minutes,
                        breaks_count = :breaks_count, energy = :energy, concentration = :concentration
                    WHERE id = :id
                """), {**values, "id": existing})
            else:
                connection.execute(text("""
                    INSERT INTO habits (user_id, habit_date, sleep_hours, sleep_quality,
                        hydration_liters, exercise_minutes, breaks_count, energy, concentration)
                    VALUES (:user_id, :habit_date, :sleep_hours, :sleep_quality,
                        :hydration_liters, :exercise_minutes, :breaks_count, :energy, :concentration)
                """), values)
    except Exception:
        return jsonify({"error": "Habit entry could not be saved."}), 503

    return jsonify({"message": "Daily habits saved."}), 200


@tracking_bp.delete("/habits/<int:entry_id>")
@login_required
def delete_habit(entry_id, user):
    try:
        with _db.engine.begin() as connection:
            result = connection.execute(text("DELETE FROM habits WHERE id = :id AND user_id = :user_id"), {"id": entry_id, "user_id": user.id})
    except Exception:
        return jsonify({"error": "Habit entry could not be deleted."}), 503
    if result.rowcount == 0:
        return jsonify({"error": "Habit entry was not found."}), 404
    return jsonify({"message": "Habit entry deleted."})


@tracking_bp.get("/check-ins")
@login_required
def checkin_history(user):
    try:
        with _db.engine.connect() as connection:
            rows = connection.execute(text("""
                SELECT id, check_in_date, mood, stress, energy, concentration, notes
                FROM daily_check_ins WHERE user_id = :user_id
                ORDER BY check_in_date DESC LIMIT 90
            """), {"user_id": user.id}).fetchall()
    except Exception:
        return jsonify({"error": "Check-in history could not be loaded."}), 503

    return jsonify({"entries": [
        {key: (value.isoformat() if hasattr(value, "isoformat") else value) for key, value in row._mapping.items()}
        for row in rows
    ]})


@tracking_bp.post("/check-ins")
@login_required
def save_checkin(user):
    payload = request.get_json(silent=True) or {}
    entry_date = valid_date(payload.get("checkInDate"))
    if not entry_date:
        return jsonify({"error": "Enter a valid date that is not in the future."}), 400

    values = {}
    for key in ("mood", "stress", "energy", "concentration"):
        number, error = optional_number(payload, key, 1, 10)
        if error:
            return jsonify({"error": error}), 400
        values[key] = number

    notes = str(payload.get("notes", "") or "").strip()
    if len(notes) > 5000:
        return jsonify({"error": "Journal entries must be 5000 characters or fewer."}), 400

    if all(value is None for value in values.values()) and not notes:
        return jsonify({"error": "Complete at least one question or add a journal note."}), 400

    try:
        checkin_values = {
            "user_id": user.id, "check_in_date": entry_date,
            "mood": values["mood"], "stress": values["stress"],
            "energy": values["energy"], "concentration": values["concentration"],
            "notes": notes or None,
        }
        with _db.engine.begin() as connection:
            existing = connection.execute(text("SELECT id FROM daily_check_ins WHERE user_id = :user_id AND check_in_date = :check_in_date"), checkin_values).scalar()
            if existing:
                connection.execute(text("""
                    UPDATE daily_check_ins SET mood = :mood, stress = :stress, energy = :energy,
                        concentration = :concentration, notes = :notes
                    WHERE id = :id
                """), {**checkin_values, "id": existing})
            else:
                connection.execute(text("""
                    INSERT INTO daily_check_ins (user_id, check_in_date, mood, stress, energy, concentration, notes)
                    VALUES (:user_id, :check_in_date, :mood, :stress, :energy, :concentration, :notes)
                """), checkin_values)
    except Exception:
        return jsonify({"error": "Check-in could not be saved."}), 503

    return jsonify({"message": "Wellbeing check-in saved."}), 200


@tracking_bp.delete("/check-ins/<int:entry_id>")
@login_required
def delete_checkin(entry_id, user):
    try:
        with _db.engine.begin() as connection:
            result = connection.execute(text("DELETE FROM daily_check_ins WHERE id = :id AND user_id = :user_id"), {"id": entry_id, "user_id": user.id})
    except Exception:
        return jsonify({"error": "Check-in could not be deleted."}), 503
    if result.rowcount == 0:
        return jsonify({"error": "Check-in was not found."}), 404
    return jsonify({"message": "Check-in deleted."})
