from flask import Blueprint, jsonify
from sqlalchemy import text

from app import _db
from app.routes.auth import login_required
from app.services.ml_analysis import (
    build_personal_dataset,
    evaluate_personal_models,
    generate_recommendations,
    identify_clusters,
)

insights_bp = Blueprint("insights", __name__, url_prefix="/api/insights")


def rows_to_dict(rows):
    return [
        {key: (value.isoformat() if hasattr(value, "isoformat") else value) for key, value in row._mapping.items()}
        for row in rows
    ]


@insights_bp.get("")
@login_required
def get_insights(user):
    categories = [category.name for category in user.categories]
    category = categories[0] if categories else "Individual"

    try:
        with _db.engine.connect() as connection:
            habits = connection.execute(text("""
                SELECT habit_date, sleep_hours, sleep_quality, hydration_liters,
                       exercise_minutes, breaks_count, energy, concentration
                FROM habits
                WHERE user_id = :user_id
                ORDER BY habit_date ASC
                LIMIT 365
            """), {"user_id": user.id}).fetchall()

            checkins = connection.execute(text("""
                SELECT check_in_date, mood, stress, energy, concentration, notes
                FROM daily_check_ins
                WHERE user_id = :user_id
                ORDER BY check_in_date ASC
                LIMIT 365
            """), {"user_id": user.id}).fetchall()

            activities = connection.execute(text("""
                SELECT activity_type, started_at, activity_date, duration_minutes,
                       distance_km, calories, intensity
                FROM activities
                WHERE user_id = :user_id
                ORDER BY COALESCE(activity_date, started_at) ASC
                LIMIT 365
            """), {"user_id": user.id}).fetchall()

            stored = connection.execute(text("""
                SELECT recommendation_text, source_type, model_name, created_at
                FROM recommendations
                WHERE user_id = :user_id
                ORDER BY created_at DESC
                LIMIT 6
            """), {"user_id": user.id}).fetchall()
    except Exception:
        return jsonify({"error": "Historical records could not be loaded for analysis."}), 503

    habit_rows = rows_to_dict(habits)
    checkin_rows = rows_to_dict(checkins)
    activity_rows = rows_to_dict(activities)

    dataset = build_personal_dataset(habit_rows, checkin_rows, activity_rows)
    supervised = evaluate_personal_models(dataset)
    clustering = identify_clusters(dataset) if not dataset.empty else {
        "status": "insufficient_data",
        "availableRows": 0,
        "message": "No personal observations are available for pattern grouping.",
    }
    recommendations = generate_recommendations(dataset, category)

    try:
        with _db.engine.begin() as connection:
            for recommendation in recommendations:
                connection.execute(text("""
                    INSERT INTO recommendations
                        (user_id, recommendation_text, source_type, model_name, is_acknowledged)
                    VALUES (:user_id, :text, :source, :model, false)
                """), {
                    "user_id": user.id,
                    "text": f"{recommendation['title']}: {recommendation['suggestion']} Reason: {recommendation['reason']}",
                    "source": recommendation["source"],
                    "model": "DecisionTree/RandomForest/KMeans" if supervised.get("status") == "evaluated" else None,
                })
    except Exception:
        pass

    trends = []
    if not dataset.empty:
        for _, row in dataset.tail(30).iterrows():
            trends.append({
                "date": row["date"].strftime("%Y-%m-%d") if hasattr(row["date"], "strftime") else str(row["date"]),
                "mood": None if str(row.get("mood", "")) == "nan" else float(row["mood"]),
                "sleepHours": None if pd_is_nan(row.get("sleep_hours")) else float(row["sleep_hours"]),
                "exerciseMinutes": None if pd_is_nan(row.get("exercise_minutes")) else float(row["exercise_minutes"]),
                "energy": None if pd_is_nan(row.get("energy")) else float(row["energy"]),
                "concentration": None if pd_is_nan(row.get("concentration")) else float(row["concentration"]),
            })

    return jsonify({
        "category": category,
        "recordCounts": {
            "habits": len(habit_rows),
            "checkIns": len(checkin_rows),
            "activities": len(activity_rows),
        },
        "availableForAnalysis": len(dataset),
        "dataStatus": "real_user_records" if dataset.__len__() > 0 else "no_usable_records",
        "trends": trends,
        "recommendations": recommendations,
        "supervisedEvaluation": supervised,
        "clustering": clustering,
        "storedRecommendations": rows_to_dict(stored),
        "disclaimer": "These insights describe user-recorded patterns only and do not diagnose medical or mental health conditions.",
    })


def pd_is_nan(value):
    try:
        import pandas as pd
        return bool(pd.isna(value))
    except Exception:
        return value is None
