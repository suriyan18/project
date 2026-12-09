from datetime import date, timedelta

import pytest

from app import create_app, _db
from app.services.neuro_cricket import NEURO_DOMAINS, generate_neuro_cricket_overview


@pytest.fixture()
def app():
    app = create_app({
        "TESTING": True,
        "SECRET_KEY": "test-secret",
        "SQLALCHEMY_DATABASE_URI": "sqlite:///:memory:",
    })
    with app.app_context():
        _db.create_all()
        from app.models.user import Category, Profile, User

        categories = Category.query.all()
        athlete = User(
            email="athlete.cricket@example.com",
            password_hash="$2b$12$unused",
            full_name="Athlete Cricket",
            categories=[categories[2]],
            profile=Profile(timezone="UTC", primary_goal="Improve T20 consistency"),
        )
        other = User(
            email="other.cricket@example.com",
            password_hash="$2b$12$unused",
            full_name="Other User",
            categories=[categories[2]],
            profile=Profile(timezone="UTC"),
        )
        _db.session.add_all([athlete, other])
        _db.session.commit()
    yield app
    with app.app_context():
        _db.drop_all()


@pytest.fixture()
def client(app):
    client = app.test_client()
    with app.app_context():
        from app.models.user import User

        user_id = User.query.filter_by(email="athlete.cricket@example.com").first().id
    with client.session_transaction() as session:
        session["user_id"] = user_id
    return client


def test_neuro_cricket_requires_authentication(app):
    anon = app.test_client()
    assert anon.get("/api/cricket-training/overview").status_code == 401
    assert anon.put("/api/cricket-training/profile", json={}).status_code == 401
    assert anon.post("/api/cricket-training/sessions", json={}).status_code == 401


@pytest.mark.parametrize("handedness", ["Right-handed", "Left-handed", "Switch-hitter"])
def test_batting_handedness_supported_with_appropriate_style_advice(client, handedness):
    res = client.put(
        "/api/cricket-training/profile",
        json={
            "role": "Batter",
            "battingHandedness": handedness,
            "bowlingArm": "Not applicable",
            "experienceLevel": "Club / School",
            "experienceYears": 4,
            "preferredFormat": "T20",
            "trainingGoal": "Reduce dot balls against spin",
            "dailyTargetMinutes": 60,
        },
    )
    assert res.status_code == 200

    overview = client.get("/api/cricket-training/overview")
    assert overview.status_code == 200
    data = overview.get_json()

    assert data["profile"]["battingHandedness"] == handedness
    assert data["dailyPractice"]["totalMinutes"] == 60
    assert data["difficulty"]["level"] in ("Foundation", "Progressive", "High-Pressure")
    domains_present = {item["domain"] for item in data["recommendedExercises"]}
    assert domains_present == set(NEURO_DOMAINS)
    assert all(item["roleScope"] == "Batter" for item in data["recommendedExercises"])
    assert "does not measure brain activity" in data["disclaimer"].lower()


@pytest.mark.parametrize("bowling_arm", ["Right-arm", "Left-arm", "Ambidextrous"])
def test_bowling_arms_supported_and_role_specific(client, bowling_arm):
    res = client.put(
        "/api/cricket-training/profile",
        json={
            "role": "Bowler",
            "battingHandedness": "Right-handed",
            "bowlingArm": bowling_arm,
            "experienceLevel": "Academy / County",
            "experienceYears": 6,
            "preferredFormat": "ODI",
            "trainingGoal": "Improve death-over channel accuracy",
        },
    )
    assert res.status_code == 200

    overview = client.get("/api/cricket-training/overview")
    assert overview.status_code == 200
    data = overview.get_json()

    assert data["profile"]["bowlingArm"] == bowling_arm
    assert all(item["roleScope"] == "Bowler" for item in data["recommendedExercises"])
    combined_adaptations = " ".join(item["handednessAdaptation"] for item in data["recommendedExercises"])
    assert bowling_arm in combined_adaptations


def test_role_validation_and_separate_advice_for_batter_bowler_allrounder():
    common_matches = [
        {"match_date": "2026-12-01", "format": "T20", "runs": 18, "balls": 24, "fours": 1, "sixes": 0, "overs": 4, "runs_conceded": 40, "wickets": 0, "strike_rate": 75.0, "economy_rate": 10.0},
        {"match_date": "2026-12-04", "format": "T20", "runs": 20, "balls": 25, "fours": 2, "sixes": 0, "overs": 4, "runs_conceded": 38, "wickets": 1, "strike_rate": 80.0, "economy_rate": 9.5},
    ]
    common_sessions = [
        {
            "id": 1, "session_date": "2026-12-06", "cricket_format": "T20", "session_focus": "All-round",
            "duration_minutes": 60, "difficulty_level": "Progressive",
            "batting_balls_faced": 40, "batting_runs_scored": 32, "batting_dot_balls": 22, "batting_mistimed_shots": 11,
            "bowling_balls_bowled": 30, "bowling_target_hits": 15, "bowling_extras": 4,
            "reaction_score": 5, "focus_rating": 5, "imagery_minutes": 2,
            "bilateral_drill_completed": 0, "variable_practice_used": 0, "confidence_after": 6,
        }
    ]

    rh_batter = generate_neuro_cricket_overview(
        {"role": "Batter", "batting_handedness": "Right-handed", "bowling_arm": "Not applicable", "preferred_format": "T20", "experience_level": "Club / School"},
        common_matches, common_sessions, [], [], today=date(2026, 12, 8),
    )
    lh_batter = generate_neuro_cricket_overview(
        {"role": "Batter", "batting_handedness": "Left-handed", "bowling_arm": "Not applicable", "preferred_format": "T20", "experience_level": "Club / School"},
        common_matches, common_sessions, [], [], today=date(2026, 12, 8),
    )
    bowler = generate_neuro_cricket_overview(
        {"role": "Bowler", "batting_handedness": "Right-handed", "bowling_arm": "Left-arm", "preferred_format": "T20", "experience_level": "Club / School"},
        common_matches, common_sessions, [], [], today=date(2026, 12, 8),
    )
    allrounder = generate_neuro_cricket_overview(
        {"role": "All-rounder", "batting_handedness": "Switch-hitter", "bowling_arm": "Ambidextrous", "preferred_format": "T20", "experience_level": "Club / School"},
        common_matches, common_sessions, [], [], today=date(2026, 12, 8),
    )

    # Separate exercises for Batter, Bowler, All-rounder
    assert {ex["id"] for ex in rh_batter["recommendedExercises"]} != {ex["id"] for ex in bowler["recommendedExercises"]}
    assert {ex["id"] for ex in bowler["recommendedExercises"]} != {ex["id"] for ex in allrounder["recommendedExercises"]}

    # Right-handed vs Left-handed batters receive style-appropriate adaptations
    rh_text = " ".join(ex["handednessAdaptation"] for ex in rh_batter["recommendedExercises"])
    lh_text = " ".join(ex["handednessAdaptation"] for ex in lh_batter["recommendedExercises"])
    assert rh_text != lh_text
    assert "right-handed" in rh_text.lower()
    assert "left-handed" in lh_text.lower()

    # Deterministic output (no randomness)
    rh_batter_repeat = generate_neuro_cricket_overview(
        {"role": "Batter", "batting_handedness": "Right-handed", "bowling_arm": "Not applicable", "preferred_format": "T20", "experience_level": "Club / School"},
        common_matches, common_sessions, [], [], today=date(2026, 12, 8),
    )
    assert rh_batter == rh_batter_repeat

    # Recorded weaknesses appear in improvement areas
    batter_area_keys = {area["key"] for area in rh_batter["improvementAreas"]}
    bowler_area_keys = {area["key"] for area in bowler["improvementAreas"]}
    assert "strike_rotation" in batter_area_keys
    assert "ball_tracking_contact" in batter_area_keys
    assert "channel_accuracy" in bowler_area_keys
    assert "release_discipline" in bowler_area_keys


def test_session_crud_validation_sklearn_and_athlete_dashboard_integration(app, client):
    # Invalid bowler profile with Not applicable bowlingArm
    bad_profile = client.put(
        "/api/cricket-training/profile",
        json={"role": "Bowler", "battingHandedness": "Right-handed", "bowlingArm": "Not applicable"},
    )
    assert bad_profile.status_code == 400

    # Valid All-rounder profile
    assert client.put(
        "/api/cricket-training/profile",
        json={
            "role": "All-rounder",
            "battingHandedness": "Left-handed",
            "bowlingArm": "Left-arm",
            "experienceLevel": "Academy / County",
            "experienceYears": 5,
            "preferredFormat": "T20",
            "trainingGoal": "Improve transition focus and strike rate",
            "dailyTargetMinutes": 70,
        },
    ).status_code == 200

    # Validation check: dot balls > balls faced
    bad_session = client.post(
        "/api/cricket-training/sessions",
        json={
            "sessionDate": date.today().isoformat(),
            "cricketFormat": "T20",
            "sessionFocus": "Batting",
            "durationMinutes": 45,
            "difficultyLevel": "Progressive",
            "battingBallsFaced": 10,
            "battingDotBalls": 15,
        },
    )
    assert bad_session.status_code == 400

    # Log 8 sessions across the past 10 days to trigger Scikit-learn clustering and RandomForest/Tree analysis
    for offset in range(8):
        s_date = (date.today() - timedelta(days=offset)).isoformat()
        resp = client.post(
            "/api/cricket-training/sessions",
            json={
                "sessionDate": s_date,
                "cricketFormat": "T20",
                "sessionFocus": "All-round",
                "durationMinutes": 45 + (offset % 4) * 10,
                "difficultyLevel": "Progressive",
                "battingBallsFaced": 30,
                "battingRunsScored": 32 + offset,
                "battingDotBalls": 10,
                "battingMistimedShots": 4,
                "bowlingBallsBowled": 24,
                "bowlingTargetHits": 16 + (offset % 3),
                "bowlingExtras": 1,
                "reactionScore": 5 + (offset % 4),
                "focusRating": 5 + ((offset + 1) % 4),
                "imageryMinutes": 5 + (offset % 5),
                "bilateralDrillCompleted": offset % 2 == 0,
                "variablePracticeUsed": True,
                "exercisesCompleted": ["Dual-role cross-lateral balance & shoulder care"],
                "perceivedEffort": 6,
                "confidenceAfter": 5 + (offset % 4),
                "selfReflection": f"Day {offset} cue test",
            },
        )
        assert resp.status_code == 200

    sessions_resp = client.get("/api/cricket-training/sessions")
    assert sessions_resp.status_code == 200
    entries = sessions_resp.get_json()["entries"]
    assert len(entries) == 8

    # Edit first session
    first_id = entries[0]["id"]
    edit_resp = client.post(
        "/api/cricket-training/sessions",
        json={
            "id": first_id,
            "sessionDate": entries[0]["session_date"],
            "cricketFormat": "T20",
            "sessionFocus": "All-round",
            "durationMinutes": 65,
            "difficultyLevel": "High-Pressure",
            "reactionScore": 8,
            "focusRating": 8,
            "confidenceAfter": 8,
            "selfReflection": "Updated reflection note",
        },
    )
    assert edit_resp.status_code == 200

    # Overview includes Scikit-learn results & weekly progress
    overview = client.get("/api/cricket-training/overview")
    assert overview.status_code == 200
    data = overview.get_json()
    assert data["weeklyProgress"]["sessionsCompleted"] >= 6
    assert data["mlAnalysis"]["clustering"]["status"] == "explored"
    assert data["mlAnalysis"]["driverModel"]["status"] == "evaluated"
    assert data["mlAnalysis"]["trends"]["focusSlope"] is not None

    # Athlete Dashboard endpoint remains fully functional alongside new module
    athlete_dash = client.get("/api/dashboard/athlete")
    assert athlete_dash.status_code == 200

    # Cross-user isolation: another user cannot delete first user's session
    other_client = app.test_client()
    with app.app_context():
        from app.models.user import User

        other_id = User.query.filter_by(email="other.cricket@example.com").first().id
    with other_client.session_transaction() as session:
        session["user_id"] = other_id
    assert other_client.delete(f"/api/cricket-training/sessions/{first_id}").status_code == 404

    # Owner can delete their own session
    assert client.delete(f"/api/cricket-training/sessions/{first_id}").status_code == 200
