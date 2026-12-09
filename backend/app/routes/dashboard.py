from datetime import date, timedelta

from flask import Blueprint, jsonify
from sqlalchemy import text

from app import _db
from app.routes.auth import login_required

dashboard_bp = Blueprint("dashboard", __name__, url_prefix="/api/dashboard")

CATEGORY_MAP = {
    "student": "Student",
    "employee": "Employee",
    "athlete": "Athlete",
    "individual": "Individual",
}


def serialise_row(row):
    return {key: (value.isoformat() if hasattr(value, "isoformat") else value) for key, value in row._mapping.items()}


@dashboard_bp.get("/<category>")
@login_required
def dashboard(category, user):
    category_name = CATEGORY_MAP.get(category.lower())
    if not category_name:
        return jsonify({"error": "Unknown dashboard category."}), 404

    selected = {item.name for item in user.categories}
    if category_name not in selected:
        return jsonify({"error": "This dashboard is not available for your account."}), 403

    today = date.today()
    start = today - timedelta(days=29)

    try:
        with _db.engine.connect() as connection:
            checkins = connection.execute(text("""
                SELECT check_in_date, mood, stress, energy, concentration
                FROM daily_check_ins
                WHERE user_id = :user_id AND check_in_date BETWEEN :start_date AND :today
                ORDER BY check_in_date ASC
            """), {"user_id": user.id, "start_date": start, "today": today}).fetchall()

            habits = connection.execute(text("""
                SELECT habit_date, sleep_hours, hydration_liters, exercise_minutes, breaks_count
                FROM habits
                WHERE user_id = :user_id AND habit_date BETWEEN :start_date AND :today
                ORDER BY habit_date ASC
            """), {"user_id": user.id, "start_date": start, "today": today}).fetchall()

            activities = connection.execute(text("""
                SELECT activity_type, started_at, duration_minutes, intensity, notes
                FROM activities
                WHERE user_id = :user_id
                ORDER BY started_at DESC
                LIMIT 10
            """), {"user_id": user.id}).fetchall()

            sports = connection.execute(text("""
                SELECT sport, record_date, metric_name, metric_value, metadata
                FROM sports_records
                WHERE user_id = :user_id
                ORDER BY record_date DESC
                LIMIT 10
            """), {"user_id": user.id}).fetchall()

            goals = connection.execute(text("""
                SELECT title, goal_type, target_value, target_unit, target_date, status
                FROM goals
                WHERE user_id = :user_id
                ORDER BY created_at DESC
                LIMIT 10
            """), {"user_id": user.id}).fetchall()

            try:
                cricket_matches = connection.execute(text("""
                    SELECT match_date, opponent, format, runs, balls, fours, sixes,
                           overs, runs_conceded, wickets, strike_rate, economy_rate
                    FROM cricket_matches
                    WHERE user_id = :user_id
                    ORDER BY match_date DESC
                    LIMIT 10
                """), {"user_id": user.id}).fetchall()
            except Exception:
                cricket_matches = []
    except Exception:
        return jsonify({"error": "Dashboard data could not be loaded."}), 503

    checkin_data = [serialise_row(row) for row in checkins]
    habit_data = [serialise_row(row) for row in habits]
    activity_data = [serialise_row(row) for row in activities]
    sport_data = [serialise_row(row) for row in sports]
    goal_data = [serialise_row(row) for row in goals]
    cricket_data = [serialise_row(row) for row in cricket_matches]

    latest_checkin = checkin_data[-1] if checkin_data else None
    latest_habit = habit_data[-1] if habit_data else None

    def average(rows, key):
        values = [float(row[key]) for row in rows if row.get(key) is not None]
        return round(sum(values) / len(values), 1) if values else None

    wellbeing = average(checkin_data, "mood")
    stress = average(checkin_data, "stress")
    energy = average(checkin_data, "energy")
    concentration = average(checkin_data, "concentration")

    return jsonify({
        "category": category_name,
        "period": {"start": start.isoformat(), "end": today.isoformat()},
        "summary": {
            "studyHours": None,
            "concentration": concentration,
            "sleepHours": average(habit_data, "sleep_hours"),
            "exerciseMinutes": average(habit_data, "exercise_minutes"),
            "workingHours": None,
            "breaks": average(habit_data, "breaks_count"),
            "energy": energy,
            "stress": stress,
            "wellbeing": wellbeing,
            "trainingMinutes": average(activity_data, "duration_minutes") if activity_data else None,
            "hydrationLiters": average(habit_data, "hydration_liters"),
            "activeGoals": sum(1 for goal in goal_data if goal.get("status") == "active"),
        },
        "checkIns": checkin_data,
        "habits": habit_data,
        "activities": activity_data,
        "sports": sport_data,
        "goals": goal_data,
        "cricketMatches": cricket_data,
        "latest": {
            "checkIn": latest_checkin,
            "habit": latest_habit,
        },
    })
