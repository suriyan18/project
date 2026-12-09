from datetime import date, timedelta

from flask import Blueprint, jsonify, request
from sqlalchemy import text

from app import _db
from app.routes.auth import login_required

reports_bp = Blueprint("reports", __name__, url_prefix="/api/reports")


@reports_bp.get("")
@login_required
def reports(user):
    period = str(request.args.get("period", "weekly")).lower()
    if period not in ("daily", "weekly", "monthly"):
        return jsonify({"error": "Period must be daily, weekly or monthly."}), 400

    today = date.today()
    days = 1 if period == "daily" else 7 if period == "weekly" else 30
    start = today - timedelta(days=days - 1)

    try:
        with _db.engine.connect() as connection:
            habits = connection.execute(text("""
                SELECT habit_date, sleep_hours, sleep_quality, hydration_liters,
                       exercise_minutes, breaks_count, energy, concentration
                FROM habits
                WHERE user_id = :user_id AND habit_date BETWEEN :start AND :today
                ORDER BY habit_date ASC
            """), {"user_id": user.id, "start": start, "today": today}).fetchall()

            checkins = connection.execute(text("""
                SELECT check_in_date, mood, stress, energy, concentration, notes
                FROM daily_check_ins
                WHERE user_id = :user_id AND check_in_date BETWEEN :start AND :today
                ORDER BY check_in_date ASC
            """), {"user_id": user.id, "start": start, "today": today}).fetchall()

            activities = connection.execute(text("""
                SELECT activity_type, COALESCE(activity_date, started_at) AS activity_date,
                       duration_minutes, distance_km, calories, pace_minutes_per_km
                FROM activities
                WHERE user_id = :user_id
                  AND COALESCE(activity_date, started_at) BETWEEN :start AND :today
                ORDER BY COALESCE(activity_date, started_at) ASC
            """), {"user_id": user.id, "start": start, "today": today}).fetchall()

            try:
                cricket = connection.execute(text("""
                    SELECT match_date, opponent, format, runs, balls, fours, sixes,
                           overs, runs_conceded, wickets, strike_rate, economy_rate
                    FROM cricket_matches
                    WHERE user_id = :user_id AND match_date BETWEEN :start AND :today
                    ORDER BY match_date ASC
                """), {"user_id": user.id, "start": start, "today": today}).fetchall()
            except Exception:
                cricket = []

            try:
                stored_recommendations = connection.execute(text("""
                    SELECT recommendation_text, source_type, model_name, created_at
                    FROM recommendations
                    WHERE user_id = :user_id
                      AND DATE(created_at) BETWEEN :start AND :today
                    ORDER BY created_at DESC
                    LIMIT 20
                """), {"user_id": user.id, "start": start, "today": today}).fetchall()
            except Exception:
                stored_recommendations = []
    except Exception:
        return jsonify({"error": "Report data could not be loaded."}), 503

    def serialize(rows):
        return [{key: (value.isoformat() if hasattr(value, "isoformat") else value)
                 for key, value in row._mapping.items()} for row in rows]

    habit_rows = serialize(habits)
    checkin_rows = serialize(checkins)
    activity_rows = serialize(activities)
    cricket_rows = serialize(cricket)
    recommendation_rows = serialize(stored_recommendations)

    def average(rows, key):
        values = [float(row[key]) for row in rows if row.get(key) is not None]
        return round(sum(values) / len(values), 1) if values else None

    total_distance = round(sum(float(row["distance_km"] or 0) for row in activity_rows), 2)
    total_duration = sum(int(row["duration_minutes"] or 0) for row in activity_rows)
    total_calories = sum(int(row["calories"] or 0) for row in activity_rows)

    return jsonify({
        "period": period,
        "range": {"start": start.isoformat(), "end": today.isoformat(), "days": days},
        "summary": {
            "habitsRecorded": len(habit_rows),
            "checkInsRecorded": len(checkin_rows),
            "activitiesRecorded": len(activity_rows),
            "cricketMatches": len(cricket_rows),
            "averageSleepHours": average(habit_rows, "sleep_hours"),
            "averageMood": average(checkin_rows, "mood"),
            "averageStress": average(checkin_rows, "stress"),
            "averageEnergy": average(checkin_rows, "energy"),
            "averageConcentration": average(checkin_rows, "concentration"),
            "totalDistanceKm": total_distance,
            "totalActivityMinutes": total_duration,
            "totalCalories": total_calories,
            "cricketRuns": sum(int(row["runs"] or 0) for row in cricket_rows),
            "cricketWickets": sum(int(row["wickets"] or 0) for row in cricket_rows),
        },
        "habits": habit_rows,
        "checkIns": checkin_rows,
        "activities": activity_rows,
        "cricket": cricket_rows,
        "recommendations": recommendation_rows,
        "disclaimer": "Reports summarize records entered by this authenticated user. No prediction or diagnosis is implied.",
    })
