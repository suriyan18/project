import json
from datetime import date

from flask import Blueprint, jsonify, request
from sqlalchemy import text

from app import _db
from app.routes.auth import login_required
from app.services.neuro_cricket import (
    VALID_BATTING_HANDEDNESS,
    VALID_BOWLING_ARMS,
    VALID_DIFFICULTY_LEVELS,
    VALID_EXPERIENCE_LEVELS,
    VALID_FORMATS,
    VALID_ROLES,
    VALID_SESSION_FOCUSES,
    generate_neuro_cricket_overview,
)

neuro_cricket_bp = Blueprint("neuro_cricket", __name__, url_prefix="/api/cricket-training")

MATCH_FORMATS = ("Test", "ODI", "T20", "Practice", "Other")


def _parse_date(value):
    try:
        parsed = date.fromisoformat(str(value))
    except (TypeError, ValueError):
        return None
    if parsed > date.today():
        return None
    return parsed


def _optional_int(payload, key, minimum, maximum):
    value = payload.get(key)
    if value in (None, ""):
        return None, None
    try:
        parsed = int(float(value))
    except (TypeError, ValueError):
        return None, f"{key} must be a whole number."
    if parsed < minimum or parsed > maximum:
        return None, f"{key} must be between {minimum} and {maximum}."
    return parsed, None


def _row_dict(row):
    result = {}
    for key, value in row._mapping.items():
        if hasattr(value, "isoformat"):
            result[key] = value.isoformat()
        else:
            result[key] = value
    return result


def _serialize_session(row):
    item = _row_dict(row)
    raw_ex = item.get("exercises_completed")
    if isinstance(raw_ex, str) and raw_ex.strip():
        try:
            item["exercises_completed"] = json.loads(raw_ex)
        except ValueError:
            item["exercises_completed"] = [part.strip() for part in raw_ex.split(",") if part.strip()]
    else:
        item["exercises_completed"] = []
    item["bilateral_drill_completed"] = bool(item.get("bilateral_drill_completed"))
    item["variable_practice_used"] = bool(item.get("variable_practice_used"))
    return item


@neuro_cricket_bp.get("/overview")
@login_required
def overview(user):
    try:
        with _db.engine.connect() as connection:
            profile_row = connection.execute(
                text("""
                    SELECT role, batting_style, bowling_style, batting_handedness, bowling_arm,
                           experience_level, experience_years, preferred_format, training_goal,
                           daily_target_minutes, focus_areas
                    FROM cricket_profiles
                    WHERE user_id = :user_id
                """),
                {"user_id": user.id},
            ).fetchone()

            match_rows = connection.execute(
                text("""
                    SELECT id, match_date, opponent, format, runs, balls, fours, sixes,
                           overs, runs_conceded, wickets, strike_rate, economy_rate
                    FROM cricket_matches
                    WHERE user_id = :user_id
                    ORDER BY match_date DESC, id DESC
                    LIMIT 180
                """),
                {"user_id": user.id},
            ).fetchall()

            session_rows = connection.execute(
                text("""
                    SELECT id, session_date, cricket_format, session_focus, duration_minutes,
                           difficulty_level, batting_balls_faced, batting_runs_scored,
                           batting_dot_balls, batting_mistimed_shots, bowling_balls_bowled,
                           bowling_target_hits, bowling_extras, reaction_score, focus_rating,
                           imagery_minutes, bilateral_drill_completed, variable_practice_used,
                           exercises_completed, perceived_effort, confidence_after, self_reflection
                    FROM cricket_training_sessions
                    WHERE user_id = :user_id
                    ORDER BY session_date DESC, id DESC
                    LIMIT 180
                """),
                {"user_id": user.id},
            ).fetchall()

            habit_rows = connection.execute(
                text("""
                    SELECT habit_date, sleep_hours, sleep_quality, hydration_liters,
                           exercise_minutes, energy, concentration
                    FROM habits
                    WHERE user_id = :user_id
                    ORDER BY habit_date DESC
                    LIMIT 60
                """),
                {"user_id": user.id},
            ).fetchall()

            checkin_rows = connection.execute(
                text("""
                    SELECT check_in_date, mood, stress, energy, concentration
                    FROM daily_check_ins
                    WHERE user_id = :user_id
                    ORDER BY check_in_date DESC
                    LIMIT 60
                """),
                {"user_id": user.id},
            ).fetchall()
    except Exception:
        return jsonify({"error": "Neuroplasticity cricket training overview could not be loaded."}), 503

    raw_profile = _row_dict(profile_row) if profile_row else None
    matches = [_row_dict(r) for r in match_rows]
    sessions = [_serialize_session(r) for r in session_rows]
    habits = [_row_dict(r) for r in habit_rows]
    checkins = [_row_dict(r) for r in checkin_rows]

    result = generate_neuro_cricket_overview(raw_profile, matches, sessions, habits, checkins)
    result["recentSessions"] = sessions[:15]
    result["recentMatches"] = matches[:10]
    return jsonify(result)


@neuro_cricket_bp.route("/profile", methods=["PUT", "POST"])
@login_required
def save_profile(user):
    payload = request.get_json(silent=True) or {}

    role = str(payload.get("role", "")).strip()
    if role not in VALID_ROLES:
        return jsonify({"error": "Select a valid cricket role (Batter, Bowler or All-rounder)."}), 400

    batting_handedness = str(payload.get("battingHandedness", "")).strip()
    if batting_handedness not in VALID_BATTING_HANDEDNESS:
        return jsonify({"error": "Select a valid batting handedness (Right-handed, Left-handed or Switch-hitter)."}), 400

    bowling_arm = str(payload.get("bowlingArm", "")).strip()
    if bowling_arm not in VALID_BOWLING_ARMS:
        return jsonify({"error": "Select a valid bowling arm (Right-arm, Left-arm, Ambidextrous or Not applicable)."}), 400
    if role in ("Bowler", "All-rounder") and bowling_arm == "Not applicable":
        return jsonify({"error": "Bowlers and All-rounders must select Right-arm, Left-arm or Ambidextrous."}), 400

    experience_level = str(payload.get("experienceLevel", "Club / School")).strip()
    if experience_level not in VALID_EXPERIENCE_LEVELS:
        return jsonify({"error": "Select a valid experience level."}), 400

    experience_years, err = _optional_int(payload, "experienceYears", 0, 60)
    if err:
        return jsonify({"error": err}), 400

    preferred_format = str(payload.get("preferredFormat", "T20")).strip()
    if preferred_format not in VALID_FORMATS:
        return jsonify({"error": "Select a valid preferred cricket format."}), 400

    training_goal = str(payload.get("trainingGoal", "") or "").strip()
    if len(training_goal) > 255:
        return jsonify({"error": "Training goal must be 255 characters or fewer."}), 400

    daily_target_minutes, err = _optional_int(payload, "dailyTargetMinutes", 15, 240)
    if err:
        return jsonify({"error": err}), 400

    focus_areas_raw = payload.get("focusAreas", "")
    if isinstance(focus_areas_raw, list):
        focus_areas = ", ".join(str(item).strip() for item in focus_areas_raw if str(item).strip())
    else:
        focus_areas = str(focus_areas_raw or "").strip()
    if len(focus_areas) > 500:
        return jsonify({"error": "Focus areas must be 500 characters or fewer."}), 400

    batting_style = str(payload.get("battingStyle", "") or "").strip()[:80] or batting_handedness
    default_bowling = "" if bowling_arm == "Not applicable" else bowling_arm
    bowling_style = str(payload.get("bowlingStyle", "") or "").strip()[:80] or default_bowling

    values = {
        "user_id": user.id,
        "role": role,
        "batting_style": batting_style or None,
        "bowling_style": bowling_style or None,
        "batting_handedness": batting_handedness,
        "bowling_arm": bowling_arm,
        "experience_level": experience_level,
        "experience_years": experience_years,
        "preferred_format": preferred_format,
        "training_goal": training_goal or None,
        "daily_target_minutes": daily_target_minutes,
        "focus_areas": focus_areas or None,
    }

    try:
        with _db.engine.begin() as connection:
            existing = connection.execute(
                text("SELECT id FROM cricket_profiles WHERE user_id = :user_id"),
                {"user_id": user.id},
            ).scalar()
            if existing:
                connection.execute(
                    text("""
                        UPDATE cricket_profiles
                        SET role = :role,
                            batting_style = :batting_style,
                            bowling_style = :bowling_style,
                            batting_handedness = :batting_handedness,
                            bowling_arm = :bowling_arm,
                            experience_level = :experience_level,
                            experience_years = :experience_years,
                            preferred_format = :preferred_format,
                            training_goal = :training_goal,
                            daily_target_minutes = :daily_target_minutes,
                            focus_areas = :focus_areas
                        WHERE id = :id
                    """),
                    {**values, "id": existing},
                )
            else:
                connection.execute(
                    text("""
                        INSERT INTO cricket_profiles (
                            user_id, role, batting_style, bowling_style,
                            batting_handedness, bowling_arm, experience_level,
                            experience_years, preferred_format, training_goal,
                            daily_target_minutes, focus_areas
                        ) VALUES (
                            :user_id, :role, :batting_style, :bowling_style,
                            :batting_handedness, :bowling_arm, :experience_level,
                            :experience_years, :preferred_format, :training_goal,
                            :daily_target_minutes, :focus_areas
                        )
                    """),
                    values,
                )
    except Exception:
        return jsonify({"error": "Cricket training profile could not be saved."}), 503

    return jsonify({"message": "Cricket training profile saved."})


@neuro_cricket_bp.get("/sessions")
@login_required
def list_sessions(user):
    try:
        with _db.engine.connect() as connection:
            rows = connection.execute(
                text("""
                    SELECT id, session_date, cricket_format, session_focus, duration_minutes,
                           difficulty_level, batting_balls_faced, batting_runs_scored,
                           batting_dot_balls, batting_mistimed_shots, bowling_balls_bowled,
                           bowling_target_hits, bowling_extras, reaction_score, focus_rating,
                           imagery_minutes, bilateral_drill_completed, variable_practice_used,
                           exercises_completed, perceived_effort, confidence_after, self_reflection
                    FROM cricket_training_sessions
                    WHERE user_id = :user_id
                    ORDER BY session_date DESC, id DESC
                    LIMIT 180
                """),
                {"user_id": user.id},
            ).fetchall()
    except Exception:
        return jsonify({"error": "Training sessions could not be loaded."}), 503
    return jsonify({"entries": [_serialize_session(row) for row in rows]})


@neuro_cricket_bp.post("/sessions")
@login_required
def save_session(user):
    payload = request.get_json(silent=True) or {}

    session_date = _parse_date(payload.get("sessionDate"))
    if not session_date:
        return jsonify({"error": "Enter a valid session date that is not in the future."}), 400

    cricket_format = str(payload.get("cricketFormat", "Practice")).strip()
    if cricket_format not in MATCH_FORMATS:
        return jsonify({"error": "Select a valid cricket format."}), 400

    session_focus = str(payload.get("sessionFocus", "All-round")).strip()
    if session_focus not in VALID_SESSION_FOCUSES:
        return jsonify({"error": "Select a valid session focus."}), 400

    duration_minutes, err = _optional_int(payload, "durationMinutes", 5, 360)
    if err:
        return jsonify({"error": err}), 400
    if duration_minutes is None:
        return jsonify({"error": "Duration in minutes is required."}), 400

    difficulty_level = str(payload.get("difficultyLevel", "Progressive")).strip()
    if difficulty_level not in VALID_DIFFICULTY_LEVELS:
        return jsonify({"error": "Select a valid difficulty level."}), 400

    bat_balls, err = _optional_int(payload, "battingBallsFaced", 0, 1000)
    if err:
        return jsonify({"error": err}), 400
    bat_runs, err = _optional_int(payload, "battingRunsScored", 0, 1000)
    if err:
        return jsonify({"error": err}), 400
    bat_dots, err = _optional_int(payload, "battingDotBalls", 0, 1000)
    if err:
        return jsonify({"error": err}), 400
    bat_mistimed, err = _optional_int(payload, "battingMistimedShots", 0, 1000)
    if err:
        return jsonify({"error": err}), 400

    if bat_balls is not None:
        if bat_dots is not None and bat_dots > bat_balls:
            return jsonify({"error": "Dot balls cannot exceed balls faced."}), 400
        if bat_mistimed is not None and bat_mistimed > bat_balls:
            return jsonify({"error": "Mistimed shots cannot exceed balls faced."}), 400

    bowl_balls, err = _optional_int(payload, "bowlingBallsBowled", 0, 600)
    if err:
        return jsonify({"error": err}), 400
    bowl_hits, err = _optional_int(payload, "bowlingTargetHits", 0, 600)
    if err:
        return jsonify({"error": err}), 400
    bowl_extras, err = _optional_int(payload, "bowlingExtras", 0, 300)
    if err:
        return jsonify({"error": err}), 400

    if bowl_balls is not None and bowl_hits is not None and bowl_hits > bowl_balls:
        return jsonify({"error": "Target hits cannot exceed balls bowled."}), 400

    reaction_score, err = _optional_int(payload, "reactionScore", 1, 10)
    if err:
        return jsonify({"error": err}), 400
    focus_rating, err = _optional_int(payload, "focusRating", 1, 10)
    if err:
        return jsonify({"error": err}), 400
    imagery_minutes, err = _optional_int(payload, "imageryMinutes", 0, 120)
    if err:
        return jsonify({"error": err}), 400
    perceived_effort, err = _optional_int(payload, "perceivedEffort", 1, 10)
    if err:
        return jsonify({"error": err}), 400
    confidence_after, err = _optional_int(payload, "confidenceAfter", 1, 10)
    if err:
        return jsonify({"error": err}), 400

    bilateral_done = bool(payload.get("bilateralDrillCompleted", False))
    variable_used = bool(payload.get("variablePracticeUsed", False))

    ex_raw = payload.get("exercisesCompleted", [])
    if isinstance(ex_raw, list):
        exercises_list = [str(item).strip() for item in ex_raw if str(item).strip()]
    elif isinstance(ex_raw, str):
        exercises_list = [part.strip() for part in ex_raw.split(",") if part.strip()]
    else:
        exercises_list = []
    exercises_json = json.dumps(exercises_list[:20])

    self_reflection = str(payload.get("selfReflection", "") or "").strip()
    if len(self_reflection) > 2000:
        return jsonify({"error": "Self-reflection notes must be 2000 characters or fewer."}), 400

    entry_id = payload.get("id")
    values = {
        "user_id": user.id,
        "session_date": session_date,
        "cricket_format": cricket_format,
        "session_focus": session_focus,
        "duration_minutes": duration_minutes,
        "difficulty_level": difficulty_level,
        "batting_balls_faced": bat_balls,
        "batting_runs_scored": bat_runs,
        "batting_dot_balls": bat_dots,
        "batting_mistimed_shots": bat_mistimed,
        "bowling_balls_bowled": bowl_balls,
        "bowling_target_hits": bowl_hits,
        "bowling_extras": bowl_extras,
        "reaction_score": reaction_score,
        "focus_rating": focus_rating,
        "imagery_minutes": imagery_minutes,
        "bilateral_drill_completed": 1 if bilateral_done else 0,
        "variable_practice_used": 1 if variable_used else 0,
        "exercises_completed": exercises_json,
        "perceived_effort": perceived_effort,
        "confidence_after": confidence_after,
        "self_reflection": self_reflection or None,
    }

    try:
        with _db.engine.begin() as connection:
            if entry_id:
                existing = connection.execute(
                    text("SELECT id FROM cricket_training_sessions WHERE id = :id AND user_id = :user_id"),
                    {"id": entry_id, "user_id": user.id},
                ).scalar()
                if not existing:
                    return jsonify({"error": "Training session was not found."}), 404
                connection.execute(
                    text("""
                        UPDATE cricket_training_sessions
                        SET session_date = :session_date,
                            cricket_format = :cricket_format,
                            session_focus = :session_focus,
                            duration_minutes = :duration_minutes,
                            difficulty_level = :difficulty_level,
                            batting_balls_faced = :batting_balls_faced,
                            batting_runs_scored = :batting_runs_scored,
                            batting_dot_balls = :batting_dot_balls,
                            batting_mistimed_shots = :batting_mistimed_shots,
                            bowling_balls_bowled = :bowling_balls_bowled,
                            bowling_target_hits = :bowling_target_hits,
                            bowling_extras = :bowling_extras,
                            reaction_score = :reaction_score,
                            focus_rating = :focus_rating,
                            imagery_minutes = :imagery_minutes,
                            bilateral_drill_completed = :bilateral_drill_completed,
                            variable_practice_used = :variable_practice_used,
                            exercises_completed = :exercises_completed,
                            perceived_effort = :perceived_effort,
                            confidence_after = :confidence_after,
                            self_reflection = :self_reflection
                        WHERE id = :id
                    """),
                    {**values, "id": entry_id},
                )
            else:
                connection.execute(
                    text("""
                        INSERT INTO cricket_training_sessions (
                            user_id, session_date, cricket_format, session_focus, duration_minutes,
                            difficulty_level, batting_balls_faced, batting_runs_scored,
                            batting_dot_balls, batting_mistimed_shots, bowling_balls_bowled,
                            bowling_target_hits, bowling_extras, reaction_score, focus_rating,
                            imagery_minutes, bilateral_drill_completed, variable_practice_used,
                            exercises_completed, perceived_effort, confidence_after, self_reflection
                        ) VALUES (
                            :user_id, :session_date, :cricket_format, :session_focus, :duration_minutes,
                            :difficulty_level, :batting_balls_faced, :batting_runs_scored,
                            :batting_dot_balls, :batting_mistimed_shots, :bowling_balls_bowled,
                            :bowling_target_hits, :bowling_extras, :reaction_score, :focus_rating,
                            :imagery_minutes, :bilateral_drill_completed, :variable_practice_used,
                            :exercises_completed, :perceived_effort, :confidence_after, :self_reflection
                        )
                    """),
                    values,
                )
    except Exception:
        return jsonify({"error": "Training session could not be saved."}), 503

    return jsonify({"message": "Cricket training session saved."})


@neuro_cricket_bp.delete("/sessions/<int:session_id>")
@login_required
def delete_session(session_id, user):
    try:
        with _db.engine.begin() as connection:
            result = connection.execute(
                text("DELETE FROM cricket_training_sessions WHERE id = :id AND user_id = :user_id"),
                {"id": session_id, "user_id": user.id},
            )
    except Exception:
        return jsonify({"error": "Training session could not be deleted."}), 503
    if result.rowcount == 0:
        return jsonify({"error": "Training session was not found."}), 404
    return jsonify({"message": "Training session deleted."})
