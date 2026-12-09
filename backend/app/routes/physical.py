from datetime import date, timedelta

from flask import Blueprint, jsonify, request
from sqlalchemy import text

from app import _db
from app.routes.auth import login_required

physical_bp = Blueprint("physical", __name__, url_prefix="/api/physical")


def parse_date(value):
    try:
        parsed = date.fromisoformat(str(value))
    except (TypeError, ValueError):
        return None
    if parsed > date.today():
        return None
    return parsed


def number(payload, key, minimum, maximum):
    value = payload.get(key)
    if value in (None, ''):
        return None, None
    try:
        result = float(value)
    except (TypeError, ValueError):
        return None, f"{key} must be a number."
    if result < minimum or result > maximum:
        return None, f"{key} must be between {minimum} and {maximum}."
    return result, None


def row_dict(row):
    return {key: (value.isoformat() if hasattr(value, 'isoformat') else value) for key, value in row._mapping.items()}


@physical_bp.get('/activities')
@login_required
def activity_history(user):
    try:
        with _db.engine.connect() as connection:
            rows = connection.execute(text("""
                SELECT id, activity_type, activity_date, duration_minutes, distance_km,
                       calories, pace_minutes_per_km, intensity, notes
                FROM activities WHERE user_id = :user_id
                ORDER BY activity_date DESC LIMIT 180
            """), {'user_id': user.id}).fetchall()
    except Exception:
        return jsonify({'error': 'Activity history could not be loaded.'}), 503
    return jsonify({'entries': [row_dict(row) for row in rows]})


@physical_bp.post('/activities')
@login_required
def save_activity(user):
    payload = request.get_json(silent=True) or {}
    activity_type = str(payload.get('activityType', '')).strip()
    allowed = {'Running', 'Walking', 'Gym', 'Swimming', 'Cycling', 'Yoga', 'Other workout'}
    if activity_type not in allowed:
        return jsonify({'error': 'Select a valid activity type.'}), 400

    activity_date = parse_date(payload.get('activityDate'))
    if not activity_date:
        return jsonify({'error': 'Enter a valid date that is not in the future.'}), 400

    duration, error = number(payload, 'durationMinutes', 1, 1440)
    if error:
        return jsonify({'error': error}), 400
    if duration is None:
        return jsonify({'error': 'Duration is required.'}), 400

    distance, error = number(payload, 'distanceKm', 0.01, 500)
    if error:
        return jsonify({'error': error}), 400
    calories, error = number(payload, 'calories', 0, 10000)
    if error:
        return jsonify({'error': error}), 400

    pace = None
    if distance:
        pace = round(float(duration) / float(distance), 2)

    intensity = str(payload.get('intensity', '')).strip()
    if intensity not in ('', 'Low', 'Moderate', 'High'):
        return jsonify({'error': 'Select a valid intensity.'}), 400
    notes = str(payload.get('notes', '') or '').strip()
    if len(notes) > 1000:
        return jsonify({'error': 'Notes must be 1000 characters or fewer.'}), 400

    entry_id = payload.get('id')
    try:
        values = {
            'user_id': user.id, 'activity_type': activity_type, 'activity_date': activity_date,
            'duration_minutes': int(duration), 'distance_km': distance,
            'calories': int(calories) if calories is not None else None,
            'pace': pace, 'intensity': intensity or None, 'notes': notes or None,
        }
        with _db.engine.begin() as connection:
            if entry_id:
                existing = connection.execute(text("SELECT id FROM activities WHERE id = :id AND user_id = :user_id"), {'id': entry_id, 'user_id': user.id}).scalar()
                if not existing:
                    return jsonify({'error': 'Activity was not found.'}), 404
                connection.execute(text("""
                    UPDATE activities SET activity_type=:activity_type, started_at=:activity_date,
                        activity_date=:activity_date, duration_minutes=:duration_minutes,
                        distance_km=:distance_km, calories=:calories, pace_minutes_per_km=:pace,
                        intensity=:intensity, notes=:notes WHERE id=:id
                """), {**values, 'id': entry_id})
            else:
                connection.execute(text("""
                    INSERT INTO activities (user_id, activity_type, started_at, activity_date,
                        duration_minutes, distance_km, calories, pace_minutes_per_km, intensity, notes)
                    VALUES (:user_id, :activity_type, :activity_date, :activity_date,
                        :duration_minutes, :distance_km, :calories, :pace, :intensity, :notes)
                """), values)
    except Exception:
        return jsonify({'error': 'Activity could not be saved.'}), 503
    return jsonify({'message': 'Activity saved.', 'paceMinutesPerKm': pace})


@physical_bp.delete('/activities/<int:entry_id>')
@login_required
def delete_activity(entry_id, user):
    try:
        with _db.engine.begin() as connection:
            result = connection.execute(text("DELETE FROM activities WHERE id=:id AND user_id=:user_id"), {'id': entry_id, 'user_id': user.id})
    except Exception:
        return jsonify({'error': 'Activity could not be deleted.'}), 503
    if result.rowcount == 0:
        return jsonify({'error': 'Activity was not found.'}), 404
    return jsonify({'message': 'Activity deleted.'})


@physical_bp.get('/cricket/profile')
@login_required
def cricket_profile(user):
    try:
        with _db.engine.connect() as connection:
            row = connection.execute(text("SELECT role, batting_style, bowling_style FROM cricket_profiles WHERE user_id=:user_id"), {'user_id': user.id}).fetchone()
    except Exception:
        return jsonify({'error': 'Cricket profile could not be loaded.'}), 503
    if not row:
        return jsonify({'profile': None})
    return jsonify({'profile': row_dict(row)})


@physical_bp.post('/cricket/profile')
@login_required
def save_cricket_profile(user):
    payload = request.get_json(silent=True) or {}
    role = str(payload.get('role', '')).strip()
    if role not in ('Batter', 'Bowler', 'All-rounder'):
        return jsonify({'error': 'Select a valid cricket role.'}), 400
    batting_style = str(payload.get('battingStyle', '')).strip()[:80]
    bowling_style = str(payload.get('bowlingStyle', '')).strip()[:80]

    try:
        with _db.engine.begin() as connection:
            existing = connection.execute(text("SELECT id FROM cricket_profiles WHERE user_id=:user_id"), {'user_id': user.id}).scalar()
            values = {'user_id': user.id, 'role': role, 'batting_style': batting_style or None, 'bowling_style': bowling_style or None}
            if existing:
                connection.execute(text("UPDATE cricket_profiles SET role=:role, batting_style=:batting_style, bowling_style=:bowling_style WHERE id=:id"), {**values, 'id': existing})
            else:
                connection.execute(text("INSERT INTO cricket_profiles (user_id, role, batting_style, bowling_style) VALUES (:user_id, :role, :batting_style, :bowling_style)"), values)
    except Exception:
        return jsonify({'error': 'Cricket profile could not be saved.'}), 503
    return jsonify({'message': 'Cricket profile saved.'})


@physical_bp.get('/cricket/matches')
@login_required
def cricket_matches(user):
    try:
        with _db.engine.connect() as connection:
            rows = connection.execute(text("""
                SELECT id, match_date, opponent, format, runs, balls, fours, sixes,
                       overs, runs_conceded, wickets, strike_rate, economy_rate
                FROM cricket_matches WHERE user_id=:user_id
                ORDER BY match_date DESC LIMIT 180
            """), {'user_id': user.id}).fetchall()
    except Exception:
        return jsonify({'error': 'Cricket history could not be loaded.'}), 503
    return jsonify({'entries': [row_dict(row) for row in rows]})


@physical_bp.post('/cricket/matches')
@login_required
def save_cricket_match(user):
    payload = request.get_json(silent=True) or {}
    match_date = parse_date(payload.get('matchDate'))
    if not match_date:
        return jsonify({'error': 'Enter a valid match date that is not in the future.'}), 400

    opponent = str(payload.get('opponent', '')).strip()
    if not opponent or len(opponent) > 150:
        return jsonify({'error': 'Opponent name is required and must be 150 characters or fewer.'}), 400
    match_format = str(payload.get('format', 'Other')).strip()
    if match_format not in ('Test', 'ODI', 'T20', 'Practice', 'Other'):
        return jsonify({'error': 'Select a valid match format.'}), 400

    runs, error = number(payload, 'runs', 0, 1000)
    if error:
        return jsonify({'error': error}), 400
    balls, error = number(payload, 'balls', 0, 1000)
    if error:
        return jsonify({'error': error}), 400
    fours, error = number(payload, 'fours', 0, 1000)
    if error:
        return jsonify({'error': error}), 400
    sixes, error = number(payload, 'sixes', 0, 1000)
    if error:
        return jsonify({'error': error}), 400
    overs, error = number(payload, 'overs', 0, 100)
    if error:
        return jsonify({'error': error}), 400
    conceded, error = number(payload, 'runsConceded', 0, 1000)
    if error:
        return jsonify({'error': error}), 400
    wickets, error = number(payload, 'wickets', 0, 20)
    if error:
        return jsonify({'error': error}), 400

    strike_rate = round((runs / balls) * 100, 2) if runs is not None and balls else None
    economy = round(conceded / overs, 2) if conceded is not None and overs else None

    entry_id = payload.get('id')
    try:
        values = {
            'user_id': user.id, 'match_date': match_date, 'opponent': opponent,
            'format': match_format, 'runs': int(runs) if runs is not None else None,
            'balls': int(balls) if balls is not None else None,
            'fours': int(fours) if fours is not None else None,
            'sixes': int(sixes) if sixes is not None else None,
            'overs': overs, 'runs_conceded': conceded,
            'wickets': int(wickets) if wickets is not None else None,
            'strike_rate': strike_rate, 'economy_rate': economy,
        }
        with _db.engine.begin() as connection:
            if entry_id:
                existing = connection.execute(text("SELECT id FROM cricket_matches WHERE id=:id AND user_id=:user_id"), {'id': entry_id, 'user_id': user.id}).scalar()
                if not existing:
                    return jsonify({'error': 'Cricket match was not found.'}), 404
                connection.execute(text("""
                    UPDATE cricket_matches SET match_date=:match_date, opponent=:opponent, format=:format,
                        runs=:runs, balls=:balls, fours=:fours, sixes=:sixes, overs=:overs,
                        runs_conceded=:runs_conceded, wickets=:wickets, strike_rate=:strike_rate,
                        economy_rate=:economy_rate WHERE id=:id
                """), {**values, 'id': entry_id})
            else:
                connection.execute(text("""
                    INSERT INTO cricket_matches (user_id, match_date, opponent, format, runs, balls, fours, sixes,
                        overs, runs_conceded, wickets, strike_rate, economy_rate)
                    VALUES (:user_id, :match_date, :opponent, :format, :runs, :balls, :fours, :sixes,
                        :overs, :runs_conceded, :wickets, :strike_rate, :economy_rate)
                """), values)
    except Exception:
        return jsonify({'error': 'Cricket match could not be saved.'}), 503
    return jsonify({'message': 'Cricket match saved.', 'strikeRate': strike_rate, 'economyRate': economy})


@physical_bp.delete('/cricket/matches/<int:entry_id>')
@login_required
def delete_cricket_match(entry_id, user):
    try:
        with _db.engine.begin() as connection:
            result = connection.execute(text("DELETE FROM cricket_matches WHERE id=:id AND user_id=:user_id"), {'id': entry_id, 'user_id': user.id})
    except Exception:
        return jsonify({'error': 'Cricket match could not be deleted.'}), 503
    if result.rowcount == 0:
        return jsonify({'error': 'Cricket match was not found.'}), 404
    return jsonify({'message': 'Cricket match deleted.'})


@physical_bp.get('/summary')
@login_required
def physical_summary(user):
    today = date.today()
    start = today - timedelta(days=29)
    try:
        with _db.engine.connect() as connection:
            activities = connection.execute(text("""
                SELECT activity_type, activity_date, duration_minutes, distance_km,
                       calories, pace_minutes_per_km
                FROM activities WHERE user_id=:user_id AND activity_date BETWEEN :start AND :today
                ORDER BY activity_date ASC
            """), {'user_id': user.id, 'start': start, 'today': today}).fetchall()
            matches = connection.execute(text("""
                SELECT match_date, runs, strike_rate, overs, wickets, economy_rate
                FROM cricket_matches WHERE user_id=:user_id
                ORDER BY match_date ASC LIMIT 30
            """), {'user_id': user.id}).fetchall()
    except Exception:
        return jsonify({'error': 'Physical progress summary could not be loaded.'}), 503

    activity_rows = [row_dict(row) for row in activities]
    match_rows = [row_dict(row) for row in matches]
    return jsonify({
        'period': {'start': start.isoformat(), 'end': today.isoformat()},
        'activities': activity_rows,
        'cricket': match_rows,
        'summary': {
            'totalDuration': sum(int(row['duration_minutes'] or 0) for row in activity_rows),
            'totalDistance': round(sum(float(row['distance_km'] or 0) for row in activity_rows), 2),
            'totalCalories': sum(int(row['calories'] or 0) for row in activity_rows),
            'matches': len(match_rows),
            'totalRuns': sum(int(row['runs'] or 0) for row in match_rows),
            'totalWickets': sum(int(row['wickets'] or 0) for row in match_rows),
        },
    })
