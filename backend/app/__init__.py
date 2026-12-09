import os
from datetime import timedelta

from dotenv import load_dotenv
from flask import Flask
from flask_cors import CORS
from flask_sqlalchemy import SQLAlchemy

load_dotenv()

_db = SQLAlchemy()


def create_app(test_config=None) -> Flask:
    app = Flask(__name__)
    app.config["SECRET_KEY"] = os.getenv("SECRET_KEY", "change-this-in-production")
    app.config["SQLALCHEMY_DATABASE_URI"] = os.getenv(
        "DATABASE_URL",
        "sqlite:///mindmotion.db",
    )
    app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
    app.config["PERMANENT_SESSION_LIFETIME"] = timedelta(seconds=int(os.getenv("SESSION_LIFETIME_SECONDS", "28800")))
    app.config["SESSION_COOKIE_HTTPONLY"] = True
    app.config["SESSION_COOKIE_SAMESITE"] = os.getenv("SESSION_COOKIE_SAMESITE", "Lax")
    app.config["SESSION_COOKIE_SECURE"] = os.getenv("SESSION_COOKIE_SECURE", "false").lower() == "true"
    if test_config:
        app.config.update(test_config)

    CORS(app, resources={r"/api/*": {"origins": os.getenv("CORS_ORIGINS", "http://localhost:5173")}}, supports_credentials=True)
    _db.init_app(app)

    from app.models import user as user_models
    from app.routes.auth import auth_bp
    from app.routes.dashboard import dashboard_bp
    from app.routes.health import health_bp
    from app.routes.tracking import tracking_bp
    from app.routes.physical import physical_bp
    from app.routes.insights import insights_bp
    from app.routes.neuro_cricket import neuro_cricket_bp
    from app.routes.reports import reports_bp

    with app.app_context():
        _db.create_all()
        if not user_models.Category.query.first():
            _db.session.add_all([
                user_models.Category(id=1, name="Student"),
                user_models.Category(id=2, name="Employee"),
                user_models.Category(id=3, name="Athlete"),
                user_models.Category(id=4, name="Individual"),
            ])
            _db.session.commit()

        if app.config["SQLALCHEMY_DATABASE_URI"].startswith("sqlite"):
            from sqlalchemy import text

            sqlite_tables = (
                """CREATE TABLE IF NOT EXISTS habits (
                    id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER NOT NULL,
                    habit_date DATE NOT NULL, sleep_hours REAL, sleep_quality INTEGER,
                    hydration_liters REAL, exercise_minutes INTEGER, breaks_count INTEGER,
                    energy INTEGER, concentration INTEGER,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    UNIQUE(user_id, habit_date))""",
                """CREATE TABLE IF NOT EXISTS daily_check_ins (
                    id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER NOT NULL,
                    check_in_date DATE NOT NULL, mood INTEGER, stress INTEGER,
                    energy INTEGER, concentration INTEGER, notes TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    UNIQUE(user_id, check_in_date))""",
                """CREATE TABLE IF NOT EXISTS activities (
                    id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER NOT NULL,
                    activity_type TEXT, started_at TEXT, duration_minutes INTEGER,
                    intensity TEXT, notes TEXT, created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP)""",
                """CREATE TABLE IF NOT EXISTS sports_records (
                    id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER NOT NULL,
                    sport TEXT, record_date DATE, metric_name TEXT, metric_value REAL,
                    metadata TEXT, created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP)""",
                """CREATE TABLE IF NOT EXISTS goals (
                    id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER NOT NULL,
                    title TEXT, goal_type TEXT, target_value REAL, target_unit TEXT,
                    target_date DATE, status TEXT DEFAULT 'active',
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP)""",
                """CREATE TABLE IF NOT EXISTS cricket_profiles (
                    id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER NOT NULL UNIQUE,
                    role TEXT NOT NULL, batting_style TEXT, bowling_style TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP)""",
                """CREATE TABLE IF NOT EXISTS cricket_matches (
                    id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER NOT NULL,
                    match_date DATE NOT NULL, opponent TEXT NOT NULL, format TEXT NOT NULL,
                    runs INTEGER, balls INTEGER, fours INTEGER, sixes INTEGER,
                    overs REAL, runs_conceded INTEGER, wickets INTEGER,
                    strike_rate REAL, economy_rate REAL,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP)""",
                """CREATE TABLE IF NOT EXISTS recommendations (
                    id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER NOT NULL,
                    recommendation_text TEXT NOT NULL, source_type TEXT NOT NULL,
                    model_name TEXT, is_acknowledged INTEGER NOT NULL DEFAULT 0,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP)""",
                """CREATE TABLE IF NOT EXISTS cricket_training_sessions (
                    id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER NOT NULL,
                    session_date DATE NOT NULL, cricket_format TEXT NOT NULL DEFAULT 'Practice',
                    session_focus TEXT NOT NULL DEFAULT 'All-round',
                    duration_minutes INTEGER NOT NULL, difficulty_level TEXT NOT NULL DEFAULT 'Progressive',
                    batting_balls_faced INTEGER, batting_runs_scored INTEGER,
                    batting_dot_balls INTEGER, batting_mistimed_shots INTEGER,
                    bowling_balls_bowled INTEGER, bowling_target_hits INTEGER,
                    bowling_extras INTEGER, reaction_score INTEGER, focus_rating INTEGER,
                    imagery_minutes INTEGER, bilateral_drill_completed INTEGER NOT NULL DEFAULT 0,
                    variable_practice_used INTEGER NOT NULL DEFAULT 0,
                    exercises_completed TEXT, perceived_effort INTEGER,
                    confidence_after INTEGER, self_reflection TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP)""",
            )
            for statement in sqlite_tables:
                _db.session.execute(text(statement))

            existing_columns = {
                row[1] for row in _db.session.execute(text("PRAGMA table_info(activities)"))
            }
            activity_columns = {
                "activity_date": "DATE",
                "distance_km": "REAL",
                "calories": "INTEGER",
                "pace_minutes_per_km": "REAL",
            }
            for column, column_type in activity_columns.items():
                if column not in existing_columns:
                    _db.session.execute(text(f"ALTER TABLE activities ADD COLUMN {column} {column_type}"))

            existing_cricket_columns = {
                row[1] for row in _db.session.execute(text("PRAGMA table_info(cricket_profiles)"))
            }
            cricket_profile_columns = {
                "batting_handedness": "TEXT",
                "bowling_arm": "TEXT",
                "experience_level": "TEXT",
                "experience_years": "INTEGER",
                "preferred_format": "TEXT",
                "training_goal": "TEXT",
                "daily_target_minutes": "INTEGER",
                "focus_areas": "TEXT",
            }
            for column, column_type in cricket_profile_columns.items():
                if column not in existing_cricket_columns:
                    _db.session.execute(text(f"ALTER TABLE cricket_profiles ADD COLUMN {column} {column_type}"))
            _db.session.execute(text("UPDATE activities SET activity_date = COALESCE(activity_date, started_at) WHERE activity_date IS NULL"))
            _db.session.commit()

    app.register_blueprint(auth_bp)
    app.register_blueprint(health_bp)
    app.register_blueprint(dashboard_bp)
    app.register_blueprint(tracking_bp)
    app.register_blueprint(physical_bp)
    app.register_blueprint(insights_bp)
    app.register_blueprint(neuro_cricket_bp)
    app.register_blueprint(reports_bp)

    return app
