from datetime import date, timedelta

import numpy as np
import pandas as pd
from sklearn.cluster import KMeans
from sklearn.ensemble import RandomForestRegressor
from sklearn.linear_model import LinearRegression
from sklearn.metrics import mean_absolute_error, mean_squared_error
from sklearn.preprocessing import StandardScaler
from sklearn.tree import DecisionTreeRegressor

VALID_ROLES = ("Batter", "Bowler", "All-rounder")
VALID_BATTING_HANDEDNESS = ("Right-handed", "Left-handed", "Switch-hitter")
VALID_BOWLING_ARMS = ("Right-arm", "Left-arm", "Ambidextrous", "Not applicable")
VALID_EXPERIENCE_LEVELS = (
    "Beginner",
    "Club / School",
    "Academy / County",
    "Semi-Pro / Elite",
)
VALID_FORMATS = ("T20", "ODI", "Test", "Multi-format")
VALID_SESSION_FOCUSES = (
    "Batting",
    "Bowling",
    "All-round",
    "Fielding & Reflexes",
    "Mental & Focus",
)
VALID_DIFFICULTY_LEVELS = ("Foundation", "Progressive", "High-Pressure")

NEURO_DOMAINS = (
    "Bilateral coordination",
    "Motor learning & variable practice",
    "Mental imagery & visualisation",
    "Focus & concentration",
    "Reaction & decision-making",
    "Repetition & progressive skill challenges",
    "Training reflection & progress tracking",
)

FORMAT_BENCHMARKS = {
    "T20": {"min_sr": 118.0, "max_econ": 8.2, "focus_cue": "rapid pre-ball reset and boundary-option clarity"},
    "ODI": {"min_sr": 78.0, "max_econ": 5.8, "focus_cue": "phase-by-phase tempo shifts and strike rotation"},
    "Test": {"min_sr": 44.0, "max_econ": 3.6, "focus_cue": "extended vigilance, leave discipline, and patience"},
    "Multi-format": {"min_sr": 82.0, "max_econ": 6.2, "focus_cue": "format-specific cue switching between sessions"},
}

DISCLAIMER_TEXT = (
    "This module applies evidence-informed motor learning principles (variable practice, "
    "attentional focus, mental imagery, reaction-decision training, bilateral coordination, "
    "progressive challenge scaling, and structured reflection) based strictly on your recorded "
    "cricket and training inputs. It does not measure brain activity or neuroplasticity directly, "
    "does not diagnose neurological or medical conditions, and does not recommend unsafe changes "
    "to your natural technique."
)


def _safe_float(value):
    if value is None or value == "":
        return None
    try:
        num = float(value)
    except (TypeError, ValueError):
        return None
    if np.isnan(num):
        return None
    return num


def _mean(values):
    clean = [float(v) for v in values if v is not None]
    return round(sum(clean) / len(clean), 2) if clean else None


def normalize_cricket_profile(raw_profile):
    """Normalize stored cricket profile fields with safe defaults without altering original meaning."""
    raw = raw_profile or {}
    role = raw.get("role") if raw.get("role") in VALID_ROLES else "Batter"

    batting_handedness = raw.get("batting_handedness")
    if batting_handedness not in VALID_BATTING_HANDEDNESS:
        style_lower = str(raw.get("batting_style") or "").lower()
        if "switch" in style_lower:
            batting_handedness = "Switch-hitter"
        elif "left" in style_lower:
            batting_handedness = "Left-handed"
        else:
            batting_handedness = "Right-handed"

    bowling_arm = raw.get("bowling_arm")
    if bowling_arm not in VALID_BOWLING_ARMS:
        bowl_lower = str(raw.get("bowling_style") or "").lower()
        if "ambidextrous" in bowl_lower or "both" in bowl_lower:
            bowling_arm = "Ambidextrous"
        elif "left" in bowl_lower:
            bowling_arm = "Left-arm"
        elif "right" in bowl_lower:
            bowling_arm = "Right-arm"
        elif role == "Batter":
            bowling_arm = "Not applicable"
        else:
            bowling_arm = "Right-arm"

    experience_level = raw.get("experience_level")
    if experience_level not in VALID_EXPERIENCE_LEVELS:
        experience_level = "Club / School"

    preferred_format = raw.get("preferred_format")
    if preferred_format not in VALID_FORMATS:
        preferred_format = "T20"

    experience_years = _safe_float(raw.get("experience_years"))
    daily_target_minutes = _safe_float(raw.get("daily_target_minutes"))

    return {
        "configured": bool(raw_profile),
        "role": role,
        "battingHandedness": batting_handedness,
        "bowlingArm": bowling_arm,
        "battingStyle": raw.get("batting_style") or "",
        "bowlingStyle": raw.get("bowling_style") or "",
        "experienceLevel": experience_level,
        "experienceYears": int(experience_years) if experience_years is not None else None,
        "preferredFormat": preferred_format,
        "trainingGoal": raw.get("training_goal") or "",
        "dailyTargetMinutes": int(daily_target_minutes) if daily_target_minutes is not None else None,
        "focusAreas": raw.get("focus_areas") or "",
    }


def compute_performance_summary(matches, sessions, habits, checkins):
    """Aggregate batting, bowling, and neuro-cognitive training metrics from real user records."""
    runs_list = [_safe_float(m.get("runs")) for m in matches if m.get("runs") is not None]
    balls_list = [_safe_float(m.get("balls")) for m in matches if m.get("balls") is not None]
    sr_list = [_safe_float(m.get("strike_rate")) for m in matches if m.get("strike_rate") is not None]
    wickets_list = [_safe_float(m.get("wickets")) for m in matches if m.get("wickets") is not None]
    econ_list = [_safe_float(m.get("economy_rate")) for m in matches if m.get("economy_rate") is not None]
    overs_list = [_safe_float(m.get("overs")) for m in matches if m.get("overs") is not None]
    fours_sum = sum(int(m.get("fours") or 0) for m in matches)
    sixes_sum = sum(int(m.get("sixes") or 0) for m in matches)

    total_runs = sum(int(r) for r in runs_list)
    total_balls = sum(int(b) for b in balls_list)
    match_sr = round((total_runs / total_balls) * 100, 1) if total_balls > 0 else _mean(sr_list)
    boundary_runs = fours_sum * 4 + sixes_sum * 6
    boundary_pct = round((boundary_runs / total_runs) * 100, 1) if total_runs > 0 else None

    total_overs = round(sum(overs_list), 1) if overs_list else 0.0
    total_wickets = sum(int(w) for w in wickets_list)
    avg_economy = _mean(econ_list)
    bowling_matches = sum(1 for m in matches if (_safe_float(m.get("overs")) or 0) > 0)
    wickets_per_bowling_match = round(total_wickets / bowling_matches, 2) if bowling_matches > 0 else None

    bat_balls_train = sum(int(s.get("batting_balls_faced") or 0) for s in sessions)
    bat_dots_train = sum(int(s.get("batting_dot_balls") or 0) for s in sessions)
    bat_mistimed_train = sum(int(s.get("batting_mistimed_shots") or 0) for s in sessions)
    bat_runs_train = sum(int(s.get("batting_runs_scored") or 0) for s in sessions)

    dot_ball_rate = round((bat_dots_train / bat_balls_train) * 100, 1) if bat_balls_train > 0 else None
    mistimed_rate = round((bat_mistimed_train / bat_balls_train) * 100, 1) if bat_balls_train > 0 else None
    training_sr = round((bat_runs_train / bat_balls_train) * 100, 1) if bat_balls_train > 0 else None

    bowl_balls_train = sum(int(s.get("bowling_balls_bowled") or 0) for s in sessions)
    bowl_hits_train = sum(int(s.get("bowling_target_hits") or 0) for s in sessions)
    bowl_extras_train = sum(int(s.get("bowling_extras") or 0) for s in sessions)

    target_accuracy = round((bowl_hits_train / bowl_balls_train) * 100, 1) if bowl_balls_train > 0 else None
    extras_rate = round((bowl_extras_train / bowl_balls_train) * 100, 1) if bowl_balls_train > 0 else None

    reaction_avg = _mean([_safe_float(s.get("reaction_score")) for s in sessions])
    focus_avg = _mean([_safe_float(s.get("focus_rating")) for s in sessions])
    imagery_avg = _mean([_safe_float(s.get("imagery_minutes")) for s in sessions])
    effort_avg = _mean([_safe_float(s.get("perceived_effort")) for s in sessions])
    confidence_avg = _mean([_safe_float(s.get("confidence_after")) for s in sessions])
    duration_avg = _mean([_safe_float(s.get("duration_minutes")) for s in sessions])

    session_count = len(sessions)
    bilateral_rate = (
        round((sum(1 for s in sessions if s.get("bilateral_drill_completed")) / session_count) * 100, 1)
        if session_count
        else None
    )
    variable_rate = (
        round((sum(1 for s in sessions if s.get("variable_practice_used")) / session_count) * 100, 1)
        if session_count
        else None
    )

    sleep_avg = _mean([_safe_float(h.get("sleep_hours")) for h in habits])
    checkin_focus_avg = _mean([_safe_float(c.get("concentration")) for c in checkins])
    stress_avg = _mean([_safe_float(c.get("stress")) for c in checkins])

    return {
        "matchesRecorded": len(matches),
        "sessionsRecorded": session_count,
        "batting": {
            "totalRuns": total_runs,
            "totalBalls": total_balls,
            "matchStrikeRate": match_sr,
            "trainingStrikeRate": training_sr,
            "boundaryPct": boundary_pct,
            "dotBallRatePct": dot_ball_rate,
            "mistimedShotRatePct": mistimed_rate,
        },
        "bowling": {
            "totalOvers": total_overs,
            "totalWickets": total_wickets,
            "averageEconomy": avg_economy,
            "wicketsPerMatch": wickets_per_bowling_match,
            "targetAccuracyPct": target_accuracy,
            "extrasRatePct": extras_rate,
        },
        "training": {
            "averageDurationMinutes": duration_avg,
            "averageReactionScore": reaction_avg,
            "averageFocusRating": focus_avg,
            "averageImageryMinutes": imagery_avg,
            "averageEffort": effort_avg,
            "averageConfidence": confidence_avg,
            "bilateralCompletionPct": bilateral_rate,
            "variablePracticePct": variable_rate,
        },
        "wellbeingContext": {
            "averageSleepHours": sleep_avg,
            "averageConcentration": checkin_focus_avg,
            "averageStress": stress_avg,
        },
    }


def _linear_slope(values):
    clean = [float(v) for v in values if v is not None]
    if len(clean) < 3:
        return None
    X = np.arange(len(clean), dtype=float).reshape(-1, 1)
    y = np.array(clean, dtype=float)
    model = LinearRegression()
    model.fit(X, y)
    return round(float(model.coef_[0]), 3)


def analyze_training_patterns_with_sklearn(matches, sessions):
    """Run deterministic Scikit-learn trend, clustering, and driver analysis on real session/match records."""
    ordered_sessions = sorted(sessions, key=lambda item: (str(item.get("session_date", "")), int(item.get("id") or 0)))
    ordered_matches = sorted(matches, key=lambda item: (str(item.get("match_date", "")), int(item.get("id") or 0)))

    trends = {
        "strikeRateSlope": _linear_slope([_safe_float(m.get("strike_rate")) for m in ordered_matches]),
        "economySlope": _linear_slope([_safe_float(m.get("economy_rate")) for m in ordered_matches]),
        "focusSlope": _linear_slope([_safe_float(s.get("focus_rating")) for s in ordered_sessions]),
        "reactionSlope": _linear_slope([_safe_float(s.get("reaction_score")) for s in ordered_sessions]),
        "confidenceSlope": _linear_slope([_safe_float(s.get("confidence_after")) for s in ordered_sessions]),
        "targetAccuracySlope": _linear_slope([
            round((float(s["bowling_target_hits"]) / float(s["bowling_balls_bowled"])) * 100, 1)
            if (_safe_float(s.get("bowling_balls_bowled")) or 0) > 0 and s.get("bowling_target_hits") is not None
            else None
            for s in ordered_sessions
        ]),
    }

    if not ordered_sessions:
        return {
            "trends": trends,
            "clustering": {
                "status": "insufficient_data",
                "minimumRequiredRows": 6,
                "availableRows": 0,
                "message": "Log at least 6 training sessions to group practice states with K-Means.",
            },
            "driverModel": {
                "status": "insufficient_data",
                "minimumRequiredRows": 8,
                "availableRows": 0,
                "message": "Log at least 8 training sessions with confidence scores to analyse training drivers.",
            },
        }

    df = pd.DataFrame(ordered_sessions)
    numeric_cols = [
        "duration_minutes",
        "reaction_score",
        "focus_rating",
        "imagery_minutes",
        "perceived_effort",
        "confidence_after",
    ]
    for col in numeric_cols:
        if col not in df:
            df[col] = np.nan
        df[col] = pd.to_numeric(df[col], errors="coerce")

    df["bilateral_num"] = (
        pd.to_numeric(df["bilateral_drill_completed"], errors="coerce").fillna(0.0)
        if "bilateral_drill_completed" in df
        else 0.0
    )
    df["variable_num"] = (
        pd.to_numeric(df["variable_practice_used"], errors="coerce").fillna(0.0)
        if "variable_practice_used" in df
        else 0.0
    )

    # K-Means clustering on training state features
    cluster_features = ["duration_minutes", "reaction_score", "focus_rating", "imagery_minutes"]
    clustering_result = {
        "status": "insufficient_data",
        "minimumRequiredRows": 6,
        "availableRows": int(len(df)),
        "message": "Log at least 6 training sessions with varying focus, reaction, or duration to group training states.",
    }
    if len(df) >= 6:
        cluster_df = df[cluster_features].copy()
        cluster_df = cluster_df.dropna(axis=1, how="all")
        for col in cluster_df:
            cluster_df[col] = cluster_df[col].fillna(cluster_df[col].median())
        cluster_df = cluster_df.loc[:, cluster_df.nunique(dropna=True) > 1]
        if cluster_df.shape[1] >= 2:
            scaler = StandardScaler()
            scaled = scaler.fit_transform(cluster_df)
            n_clusters = 3 if len(df) >= 10 else 2
            kmeans = KMeans(n_clusters=n_clusters, random_state=42, n_init=10)
            labels = kmeans.fit_predict(scaled)
            clusters = []
            for idx in range(n_clusters):
                group = df.iloc[np.where(labels == idx)[0]]
                clusters.append({
                    "cluster": idx + 1,
                    "sessions": int(len(group)),
                    "avgDurationMinutes": _mean(group["duration_minutes"].dropna().tolist()),
                    "avgFocusRating": _mean(group["focus_rating"].dropna().tolist()),
                    "avgReactionScore": _mean(group["reaction_score"].dropna().tolist()),
                    "avgConfidence": _mean(group["confidence_after"].dropna().tolist()),
                })
            clustering_result = {
                "status": "explored",
                "clusterCount": n_clusters,
                "features": list(cluster_df.columns),
                "clusters": clusters,
            }

    # Supervised driver evaluation using DecisionTreeRegressor & RandomForestRegressor
    feature_cols = [
        "duration_minutes",
        "reaction_score",
        "focus_rating",
        "imagery_minutes",
        "bilateral_num",
        "variable_num",
    ]
    target_df = df.dropna(subset=["confidence_after"]).copy()
    driver_result = {
        "status": "insufficient_data",
        "minimumRequiredRows": 8,
        "availableRows": int(len(target_df)),
        "message": "Log at least 8 training sessions with post-session confidence ratings for Decision Tree / Random Forest analysis.",
    }

    if len(target_df) >= 8 and target_df["confidence_after"].nunique() > 1:
        X = target_df[feature_cols].copy()
        for col in feature_cols:
            median = X[col].median()
            X[col] = X[col].fillna(0.0 if pd.isna(median) else median)
        y = target_df["confidence_after"].astype(float)

        rf = RandomForestRegressor(n_estimators=60, max_depth=4, min_samples_leaf=2, random_state=42)
        dt = DecisionTreeRegressor(max_depth=3, min_samples_leaf=2, random_state=42)

        if len(target_df) >= 10:
            split = max(6, int(len(target_df) * 0.8))
            if split < len(target_df):
                X_train, X_test = X.iloc[:split], X.iloc[split:]
                y_train, y_test = y.iloc[:split], y.iloc[split:]
                rf.fit(X_train, y_train)
                dt.fit(X_train, y_train)
                rf_pred = rf.predict(X_test)
                dt_pred = dt.predict(X_test)
                metrics = {
                    "RandomForest": {
                        "mae": round(float(mean_absolute_error(y_test, rf_pred)), 3),
                        "rmse": round(float(np.sqrt(mean_squared_error(y_test, rf_pred))), 3),
                    },
                    "DecisionTree": {
                        "mae": round(float(mean_absolute_error(y_test, dt_pred)), 3),
                        "rmse": round(float(np.sqrt(mean_squared_error(y_test, dt_pred))), 3),
                    },
                }
            else:
                rf.fit(X, y)
                dt.fit(X, y)
                metrics = None
        else:
            rf.fit(X, y)
            dt.fit(X, y)
            metrics = None

        label_map = {
            "duration_minutes": "Session duration",
            "reaction_score": "Reaction & cue speed",
            "focus_rating": "Focus consistency",
            "imagery_minutes": "Mental imagery time",
            "bilateral_num": "Bilateral coordination",
            "variable_num": "Variable practice",
        }
        importances = sorted(
            [
                {"feature": label_map[col], "importance": round(float(imp), 3)}
                for col, imp in zip(feature_cols, rf.feature_importances_)
            ],
            key=lambda item: item["importance"],
            reverse=True,
        )
        driver_result = {
            "status": "evaluated",
            "target": "Post-session confidence rating",
            "availableRows": int(len(target_df)),
            "topDrivers": importances[:4],
            "metrics": metrics,
        }

    return {
        "trends": trends,
        "clustering": clustering_result,
        "driverModel": driver_result,
    }


def identify_improvement_areas(profile, summary, sklearn_analysis):
    """Deterministically identify role-specific improvement areas from recorded data."""
    role = profile["role"]
    fmt = profile["preferredFormat"]
    benchmark = FORMAT_BENCHMARKS.get(fmt, FORMAT_BENCHMARKS["T20"])
    batting = summary["batting"]
    bowling = summary["bowling"]
    training = summary["training"]
    wellbeing = summary["wellbeingContext"]
    trends = sklearn_analysis.get("trends", {})
    areas = []

    def add_area(key, title, priority, domain, evidence, action_focus):
        areas.append({
            "key": key,
            "title": title,
            "priority": priority,
            "domain": domain,
            "evidence": evidence,
            "actionFocus": action_focus,
        })

    # Batting checks (Batter & All-rounder)
    if role in ("Batter", "All-rounder"):
        sr = batting["matchStrikeRate"]
        dot_rate = batting["dotBallRatePct"]
        if (sr is not None and sr < benchmark["min_sr"]) or (dot_rate is not None and dot_rate > 42.0):
            ev_parts = []
            if sr is not None and sr < benchmark["min_sr"]:
                ev_parts.append(f"recorded strike rate is {sr} vs {fmt} target {benchmark['min_sr']}")
            if dot_rate is not None and dot_rate > 42.0:
                ev_parts.append(f"training dot-ball rate is {dot_rate}%")
            add_area(
                "strike_rotation",
                "Strike rotation and scoring tempo",
                "High",
                "Reaction & decision-making",
                "; ".join(ev_parts).capitalize() + ".",
                "Improve late gap-recognition and early single options without forcing risky shots.",
            )

        mistimed = batting["mistimedShotRatePct"]
        if mistimed is not None and mistimed >= 20.0:
            add_area(
                "ball_tracking_contact",
                "Visual ball-tracking and contact precision",
                "High",
                "Focus & concentration",
                f"Recorded mistimed shot rate is {mistimed}% across training balls faced.",
                "Sharpen quiet-eye release tracking and balanced head position while preserving natural bat swing.",
            )

        if trends.get("strikeRateSlope") is not None and trends["strikeRateSlope"] < -2.0:
            add_area(
                "tempo_trend",
                "Recent scoring tempo dip",
                "Medium",
                "Motor learning & variable practice",
                f"Match strike rate trend shows a recent slope of {trends['strikeRateSlope']}.",
                "Introduce interleaved pace/spin practice feeds to rebuild adaptable timing.",
            )

    # Bowling checks (Bowler & All-rounder)
    if role in ("Bowler", "All-rounder"):
        econ = bowling["averageEconomy"]
        target_acc = bowling["targetAccuracyPct"]
        if (econ is not None and econ > benchmark["max_econ"]) or (target_acc is not None and target_acc < 65.0):
            ev_parts = []
            if econ is not None and econ > benchmark["max_econ"]:
                ev_parts.append(f"recorded economy rate is {econ} vs {fmt} benchmark {benchmark['max_econ']}")
            if target_acc is not None and target_acc < 65.0:
                ev_parts.append(f"target-zone accuracy is {target_acc}%")
            add_area(
                "channel_accuracy",
                "Channel precision and length control",
                "High",
                "Repetition & progressive skill challenges",
                "; ".join(ev_parts).capitalize() + ".",
                "Use external target-zone cues and variable-target overs rather than grooved single-spot bowling.",
            )

        extras = bowling["extrasRatePct"]
        if extras is not None and extras >= 8.0:
            add_area(
                "release_discipline",
                "Release rhythm and extras reduction",
                "High",
                "Bilateral coordination",
                f"Recorded extras rate is {extras}% of balls bowled in training.",
                "Reinforce non-bowling-arm front-side stability and consistent run-up rhythm cues.",
            )

        wpm = bowling["wicketsPerMatch"]
        if wpm is not None and wpm < 1.0 and summary["matchesRecorded"] >= 2:
            add_area(
                "wicket_variation",
                "Tactical deception and variation sequencing",
                "Medium",
                "Motor learning & variable practice",
                f"Averaging {wpm} wickets per bowling match across {summary['matchesRecorded']} matches.",
                "Pair stock delivery execution with subtle pace or angle changes under variable batter cues.",
            )

    # All-rounder specific load & switching check
    if role == "All-rounder":
        avg_dur = training["averageDurationMinutes"]
        effort = training["averageEffort"]
        if (avg_dur is not None and avg_dur >= 95) or (effort is not None and effort >= 8.0):
            add_area(
                "dual_load_pacing",
                "Dual-discipline workload and recovery pacing",
                "High",
                "Training reflection & progress tracking",
                "High recorded session load across combined batting and bowling demands.",
                "Split batting and bowling cognitive blocks cleanly with deliberate recovery resets.",
            )
        else:
            add_area(
                "role_switching",
                "Batting-to-bowling attentional switching",
                "Medium",
                "Focus & concentration",
                "All-rounder role requires switching rapidly between reactive batting and proactive bowling.",
                "Use a 60-second mental reset and visual cue routine between batting and bowling blocks.",
            )

    # Neuro-cognitive & motor learning training checks (all roles)
    reaction = training["averageReactionScore"]
    if reaction is not None and reaction < 6.5:
        add_area(
            "reaction_speed",
            "Perceptual reaction and decision timing",
            "High",
            "Reaction & decision-making",
            f"Average recorded reaction score is {reaction}/10.",
            "Train late-cue visual discrimination and rapid decision calls under time constraints.",
        )

    focus = training["averageFocusRating"]
    checkin_conc = wellbeing["averageConcentration"]
    if (focus is not None and focus < 6.5) or (checkin_conc is not None and checkin_conc < 6.0):
        ev = f"Session focus averages {focus}/10" if focus is not None else f"Daily concentration averages {checkin_conc}/10"
        add_area(
            "sustained_focus",
            "Sustained attention and between-ball reset",
            "High",
            "Focus & concentration",
            ev + ".",
            "Use structured pre-ball quiet-eye routines and distraction-recovery anchors.",
        )

    if training["bilateralCompletionPct"] is not None and training["bilateralCompletionPct"] < 55.0:
        add_area(
            "bilateral_coordination",
            "Bilateral balance and non-dominant coordination",
            "Medium",
            "Bilateral coordination",
            f"Bilateral coordination drills completed in {training['bilateralCompletionPct']}% of sessions.",
            "Integrate 8-10 minutes of non-dominant hand-eye and single-leg balance work during warm-up.",
        )

    if training["variablePracticePct"] is not None and training["variablePracticePct"] < 55.0:
        add_area(
            "variable_practice",
            "Adaptive variable practice transfer",
            "Medium",
            "Motor learning & variable practice",
            f"Variable practice used in {training['variablePracticePct']}% of recorded sessions.",
            "Shift from predictable blocked drills to randomized delivery lengths, speeds, and angles.",
        )

    if training["averageImageryMinutes"] is not None and training["averageImageryMinutes"] < 5.0:
        add_area(
            "mental_imagery",
            "Structured mental imagery rehearsal",
            "Medium",
            "Mental imagery & visualisation",
            f"Mental imagery averages {training['averageImageryMinutes']} min per session.",
            "Add 5-8 minutes of vivid first-person tactical and target visualisation before practice.",
        )

    # Goal-driven improvement area if user entered a goal or focus area
    goal_text = (profile.get("trainingGoal") or "").strip()
    if goal_text and len(areas) < 5:
        add_area(
            "goal_alignment",
            f"Goal focus: {goal_text}",
            "Medium",
            "Repetition & progressive skill challenges",
            f"Aligned directly to your recorded {profile['preferredFormat']} {role.lower()} training goal.",
            "Break the goal into measurable weekly micro-challenges and log post-session reflections.",
        )

    # Cold-start baseline areas when user has not logged matches or sessions yet
    if not areas:
        if role == "Batter":
            add_area(
                "baseline_batter",
                "Baseline visual tracking and tempo profiling",
                "Medium",
                "Focus & concentration",
                f"No match or training sessions logged yet for your {profile['battingHandedness']} {fmt} batting profile.",
                "Record 2-3 net sessions with dot-ball, mistimed-shot, focus, and reaction inputs to unlock targeted diagnostics.",
            )
        elif role == "Bowler":
            add_area(
                "baseline_bowler",
                "Baseline channel accuracy and release profiling",
                "Medium",
                "Repetition & progressive skill challenges",
                f"No match or training sessions logged yet for your {profile['bowlingArm']} {fmt} bowling profile.",
                "Log target-zone hits, extras, focus, and reaction scores over 2-3 sessions for personalised diagnostics.",
            )
        else:
            add_area(
                "baseline_allrounder",
                "Baseline dual-discipline profiling",
                "Medium",
                "Training reflection & progress tracking",
                f"No sessions logged yet for your {profile['battingHandedness']} / {profile['bowlingArm']} all-rounder profile.",
                "Record both batting and bowling training blocks to balance workload and pinpoint priority improvements.",
            )

    return areas[:6]


def compute_difficulty_level(profile, summary):
    """Determine Foundation, Progressive, or High-Pressure difficulty from experience and recorded metrics."""
    exp = profile["experienceLevel"]
    focus = summary["training"]["averageFocusRating"]
    reaction = summary["training"]["averageReactionScore"]
    confidence = summary["training"]["averageConfidence"]
    sessions = summary["sessionsRecorded"]

    if exp == "Beginner":
        level = "Foundation"
        rationale = "Beginner profile: prioritizes clean external cues, comfortable tempo, and safe coordination before adding match pressure."
    elif exp == "Semi-Pro / Elite":
        if focus is not None and reaction is not None and focus >= 7.0 and reaction >= 7.0:
            level = "High-Pressure"
            rationale = "Elite experience with strong recorded focus and reaction scores supports high-pressure variable constraints."
        else:
            level = "Progressive"
            rationale = "Elite profile calibrated to Progressive load until recorded focus and reaction ratings stabilize above 7/10."
    elif exp == "Academy / County":
        if sessions >= 4 and (focus or 0) >= 7.5 and (confidence or 0) >= 7.5:
            level = "High-Pressure"
            rationale = "Academy profile with consistent high focus and confidence is ready for High-Pressure scenario drills."
        else:
            level = "Progressive"
            rationale = "Academy/County profile uses Progressive contextual interference to bridge nets and match pressure."
    else:
        # Club / School
        if sessions >= 5 and (focus or 0) >= 8.0 and (reaction or 0) >= 8.0:
            level = "High-Pressure"
            rationale = "Strong multi-session focus and reaction consistency supports stepping up to High-Pressure drills."
        elif sessions >= 2 and ((focus is not None and focus < 5.0) or (confidence is not None and confidence < 5.0)):
            level = "Foundation"
            rationale = "Recent focus or confidence ratings suggest consolidating fundamentals at Foundation intensity first."
        else:
            level = "Progressive"
            rationale = "Club/School profile balanced at Progressive challenge to develop adaptable skill execution."

    return {"level": level, "rationale": rationale}


def compute_daily_practice_plan(profile, summary, difficulty_info):
    """Calculate personalised daily practice duration and safe time breakdown."""
    exp_defaults = {
        "Beginner": 40,
        "Club / School": 55,
        "Academy / County": 75,
        "Semi-Pro / Elite": 90,
    }
    base_minutes = profile["dailyTargetMinutes"] or exp_defaults.get(profile["experienceLevel"], 55)
    if profile["role"] == "All-rounder" and not profile["dailyTargetMinutes"]:
        base_minutes = min(105, base_minutes + 15)

    sleep = summary["wellbeingContext"]["averageSleepHours"]
    stress = summary["wellbeingContext"]["averageStress"]
    effort = summary["training"]["averageEffort"]

    adjustment_note = "Aligned to your experience level and training goal."
    if (sleep is not None and sleep < 6.5) or (stress is not None and stress >= 8.0) or (effort is not None and effort >= 8.5):
        base_minutes = max(30, round(base_minutes * 0.8))
        adjustment_note = "Scaled down by 20% to protect motor-learning quality during higher fatigue, stress, or low sleep."
    elif difficulty_info["level"] == "High-Pressure" and not profile["dailyTargetMinutes"]:
        base_minutes = min(110, base_minutes + 5)

    bilateral = max(6, round(base_minutes * 0.15))
    variable_skill = max(12, round(base_minutes * 0.35))
    reaction_decision = max(8, round(base_minutes * 0.22))
    focus_imagery = max(6, round(base_minutes * 0.18))
    reflection = max(4, base_minutes - (bilateral + variable_skill + reaction_decision + focus_imagery))

    return {
        "totalMinutes": int(base_minutes),
        "weeklyTargetMinutes": int(base_minutes * 5),
        "adjustmentNote": adjustment_note,
        "breakdown": [
            {"phase": "Bilateral coordination warm-up", "minutes": int(bilateral)},
            {"phase": "Variable motor-learning skill block", "minutes": int(variable_skill)},
            {"phase": "Reaction & decision-making drills", "minutes": int(reaction_decision)},
            {"phase": "Mental imagery & focus reset", "minutes": int(focus_imagery)},
            {"phase": "Reflection & progress logging", "minutes": int(reflection)},
        ],
    }


def _handedness_batting_context(handedness):
    if handedness == "Left-handed":
        return {
            "label": "Left-handed batter",
            "bilateral_cue": "Lead with non-dominant right-hand stability and right-side single-leg balance while preserving your natural left-handed bat swing.",
            "tracking_cue": "Track right-arm over-the-wicket angles angling across your body and left-arm around-the-wicket angles into the stumps.",
            "imagery_cue": "Visualise opening off-side gaps behind point/cover and accessing the leg-side arc from a balanced left-handed stance.",
        }
    if handedness == "Switch-hitter":
        return {
            "label": "Switch-hitting batter",
            "bilateral_cue": "Pair symmetrical orthodox and reverse-stance footwork hops with balanced left/right hand-eye catching without forcing strained shoulder twists.",
            "tracking_cue": "Commit to your stance early only after reading release cue colour/call, ensuring head stability across both left and right alignments.",
            "imagery_cue": "Rehearse smooth weight transfer and clean eye-line transitions between orthodox and switch stances before facing live feeds.",
        }
    return {
        "label": "Right-handed batter",
        "bilateral_cue": "Build non-dominant left-hand top-hand control and left-side front-foot balance while keeping your natural right-handed swing path.",
        "tracking_cue": "Track left-arm over-the-wicket angles moving across you and right-arm around-the-wicket angles attacking the pads/off-stump.",
        "imagery_cue": "Visualise clean head-over-ball alignment through cover and mid-wicket pockets from your natural right-handed guard.",
    }


def _bowling_arm_context(arm):
    if arm == "Left-arm":
        return {
            "label": "Left-arm bowler",
            "bilateral_cue": "Strengthen non-dominant right-arm front-side alignment and right-hip brace stability without altering your natural left-arm action.",
            "tactical_cue": "Alternate over-the-wicket angles across right-handers with around-the-wicket lines to left-handers.",
            "imagery_cue": "Visualise your release point from the left of the crease hitting the top of off-stump before starting your run-up.",
        }
    if arm == "Ambidextrous":
        return {
            "label": "Ambidextrous bowler",
            "bilateral_cue": "Maintain symmetrical shoulder/hip dissociation and balanced landing-leg conditioning across both left-arm and right-arm spells, capping volume safely per arm.",
            "tactical_cue": "Use pre-set match rules (batter handedness and field spread) to choose your bowling arm decisively before the mark.",
            "imagery_cue": "Rehearse distinct left-arm and right-arm release checkpoints separately so motor cues stay crisp for each arm.",
        }
    return {
        "label": "Right-arm bowler",
        "bilateral_cue": "Develop non-dominant left-arm front-side pull control and front-leg brace balance while protecting your natural right-arm bowling mechanics.",
        "tactical_cue": "Vary crease width and over/around-the-wicket angles smoothly for right-handed and left-handed batters.",
        "imagery_cue": "Visualise a calm run-up rhythm and crisp seam presentation landing on your target channel before each delivery.",
    }


def build_personalized_exercises(profile, improvement_areas, difficulty_info, practice_plan):
    """Generate separate, deterministic, neuroplasticity-informed exercises for Batters, Bowlers, and All-rounders."""
    role = profile["role"]
    fmt = profile["preferredFormat"]
    level = difficulty_info["level"]
    bat_ctx = _handedness_batting_context(profile["battingHandedness"])
    bowl_ctx = _bowling_arm_context(profile["bowlingArm"])
    area_map = {area["key"]: area for area in improvement_areas}
    goal_note = f"Supports goal: {profile['trainingGoal']}." if profile["trainingGoal"] else f"Calibrated for {fmt} demands."

    def make_ex(ex_id, domain, title, description, adaptation, minutes, reason, safety_note):
        return {
            "id": ex_id,
            "domain": domain,
            "title": title,
            "description": description,
            "handednessAdaptation": adaptation,
            "roleScope": role,
            "targetMinutes": int(minutes),
            "difficulty": level,
            "reason": reason,
            "safetyNote": safety_note,
        }

    if role == "Batter":
        strike_reason = area_map["strike_rotation"]["evidence"] if "strike_rotation" in area_map else f"Maintains {fmt} scoring adaptability. {goal_note}"
        contact_reason = area_map["ball_tracking_contact"]["evidence"] if "ball_tracking_contact" in area_map else f"Supports consistent sweet-spot contact for {bat_ctx['label']}s."
        react_reason = area_map["reaction_speed"]["evidence"] if "reaction_speed" in area_map else f"Sharpens late visual release reading against pace and spin. {goal_note}"
        bilat_reason = area_map["bilateral_coordination"]["evidence"] if "bilateral_coordination" in area_map else f"Reinforces cross-lateral balance and top-hand stability for {bat_ctx['label']}s."
        var_reason = area_map["variable_practice"]["evidence"] if "variable_practice" in area_map else f"Applies contextual interference so timing transfers from nets to {fmt} matches."
        img_reason = area_map["mental_imagery"]["evidence"] if "mental_imagery" in area_map else f"Builds pre-delivery visual clarity without physical fatigue."
        focus_reason = area_map["sustained_focus"]["evidence"] if "sustained_focus" in area_map else f"Supports between-ball reset routines suited to {fmt} tempo."

        return [
            make_ex(
                "bat-bilateral",
                "Bilateral coordination",
                "Non-dominant top-hand & single-leg ball catch",
                "Perform alternating underarm tennis-ball catches with your non-dominant hand while holding a 2-second single-leg stance, then transition into shadow front-foot alignments.",
                bat_ctx["bilateral_cue"],
                practice_plan["breakdown"][0]["minutes"],
                bilat_reason,
                "Keep shoulders relaxed and maintain your natural grip and stance width.",
            ),
            make_ex(
                "bat-variable",
                "Motor learning & variable practice",
                "Interleaved angle & length net blocks",
                "Face randomized 6-ball sets mixing full, back-of-a-length, and slower deliveries from varied release angles instead of repeating one shot consecutively.",
                bat_ctx["tracking_cue"],
                practice_plan["breakdown"][1]["minutes"],
                var_reason,
                "Do not force artificial bat-path changes; focus on reading length early and balancing onto the ball.",
            ),
            make_ex(
                "bat-imagery",
                "Mental imagery & visualisation",
                "First-person release-to-gap visualisation",
                "Close your eyes for 60 seconds before each net set and vividly rehearse watching the bowler's hand, judging bounce, and executing balanced strike rotation.",
                bat_ctx["imagery_cue"],
                max(4, practice_plan["breakdown"][3]["minutes"] // 2),
                img_reason,
                "Visualise your natural fluent swing and comfortable footwork rhythm.",
            ),
            make_ex(
                "bat-focus",
                "Focus & concentration",
                "Quiet-eye pre-ball anchor & reset cue",
                "Fix your gaze softly on the bowler's release window for 1.5 seconds before delivery, then step away and take one slow exhale between every ball.",
                f"Tailored for {bat_ctx['label']}s managing {FORMAT_BENCHMARKS.get(fmt, FORMAT_BENCHMARKS['T20'])['focus_cue']}.",
                max(4, practice_plan["breakdown"][3]["minutes"] - max(4, practice_plan["breakdown"][3]["minutes"] // 2)),
                focus_reason,
                "Use an external focus cue (watching the seam/release zone) rather than overthinking body parts.",
            ),
            make_ex(
                "bat-reaction",
                "Reaction & decision-making",
                "Two-colour call & late shot-selection drill",
                "Feeder holds or calls a colour/field zone just before release: green signals positive single/boundary intent, amber signals soft-hand defence or leave.",
                f"{bat_ctx['tracking_cue']} {strike_reason}",
                practice_plan["breakdown"][2]["minutes"],
                react_reason,
                "Maintain balanced posture first; never lunge blindly to meet a late cue.",
            ),
            make_ex(
                "bat-progressive",
                "Repetition & progressive skill challenges",
                f"{level} scenario chase simulation",
                "Play 18-ball structured blocks with live scorecard constraints (e.g., max 2 consecutive dots or target boundary pocket per over) scaled to your current level.",
                f"Adapted for {bat_ctx['label']} scoring zones in {fmt} cricket. {contact_reason}",
                max(8, practice_plan["breakdown"][1]["minutes"] // 2),
                strike_reason,
                "Increase speed or field constraints gradually only when balance and contact feel natural.",
            ),
            make_ex(
                "bat-reflection",
                "Training reflection & progress tracking",
                "Post-session cue & dot-ball reflection",
                "Record balls faced, dot balls, mistimed shots, reaction score, focus rating, and one cue that helped your timing today.",
                f"Tracks week-on-week transfer for your {bat_ctx['label']} {fmt} profile.",
                practice_plan["breakdown"][4]["minutes"],
                "Structured self-reflection consolidates effective movement cues between sessions.",
                "Review trends constructively without forcing overnight technical overhauls.",
            ),
        ]

    if role == "Bowler":
        acc_reason = area_map["channel_accuracy"]["evidence"] if "channel_accuracy" in area_map else f"Builds consistent target-zone landing for {fmt} overs. {goal_note}"
        rel_reason = area_map["release_discipline"]["evidence"] if "release_discipline" in area_map else f"Reduces wides/no-balls through repeatable run-up rhythm."
        var_reason = area_map["wicket_variation"]["evidence"] if "wicket_variation" in area_map else f"Develops tactical sequencing across batter types in {fmt} cricket."
        bilat_reason = area_map["bilateral_coordination"]["evidence"] if "bilateral_coordination" in area_map else f"Supports symmetrical front-side stability for {bowl_ctx['label']}s."
        img_reason = area_map["mental_imagery"]["evidence"] if "mental_imagery" in area_map else f"Sharpens target-cone imagery before run-up initiation."
        focus_reason = area_map["sustained_focus"]["evidence"] if "sustained_focus" in area_map else f"Sustains composure across multi-over spells and death/pressure overs."
        react_reason = area_map["reaction_speed"]["evidence"] if "reaction_speed" in area_map else f"Improves mid-over tactical adjustment when batters move in the crease."

        return [
            make_ex(
                "bowl-bilateral",
                "Bilateral coordination",
                "Cross-lateral medicine/tennis ball front-side alignment",
                "Perform single-leg landing holds paired with non-bowling-arm target pointing and alternating-hand wall rebounds to sharpen torso stability.",
                bowl_ctx["bilateral_cue"],
                practice_plan["breakdown"][0]["minutes"],
                bilat_reason,
                "Never alter your natural shoulder path or force an unnatural bowling arm unless supervised as an ambidextrous specialist.",
            ),
            make_ex(
                "bowl-variable",
                "Motor learning & variable practice",
                "Randomized 3-zone target over",
                "Bowl 6-ball overs where each delivery targets a different called length/channel (top of off, fourth-stump yorker, back-of-a-length) instead of bowling 6 identical balls.",
                bowl_ctx["tactical_cue"],
                practice_plan["breakdown"][1]["minutes"],
                var_reason,
                "Use smooth run-up rhythm; adjust target externally rather than forcing mid-action mechanical tweaks.",
            ),
            make_ex(
                "bowl-imagery",
                "Mental imagery & visualisation",
                "Pre-run-up target cone & seam visualisation",
                "At the top of your mark, spend 10 seconds visualising the ball's flight arc and exact bounce zone before starting your run-up.",
                bowl_ctx["imagery_cue"],
                max(4, practice_plan["breakdown"][3]["minutes"] // 2),
                img_reason,
                "Keep breathing calm and run-up steps natural.",
            ),
            make_ex(
                "bowl-focus",
                "Focus & concentration",
                "Mark-to-crease reset & spell composure",
                "Establish a consistent 2-step reset routine walking back to your mark (exhale, pick target spot, commit) especially after a boundary or extra.",
                f"Tailored for {bowl_ctx['label']}s handling {fmt} spell demands. {rel_reason}",
                max(4, practice_plan["breakdown"][3]["minutes"] - max(4, practice_plan["breakdown"][3]["minutes"] // 2)),
                focus_reason,
                "Avoid rushing back to the mark when fatigued; maintain safe pacing between balls.",
            ),
            make_ex(
                "bowl-reaction",
                "Reaction & decision-making",
                "Late batter-movement adjustment drill",
                "Batter or coach gives a late movement cue (stepping down, backing away, or shuffling across) during the run-up so you select the optimal length counter.",
                f"{bowl_ctx['tactical_cue']} {goal_note}",
                practice_plan["breakdown"][2]["minutes"],
                react_reason,
                "Commit to a safe, natural delivery variation—never twist suddenly mid-delivery stride.",
            ),
            make_ex(
                "bowl-progressive",
                "Repetition & progressive skill challenges",
                f"{level} target-hit pressure challenge",
                "Bowl 12–18 balls aiming for >=70% cone-zone hits with zero front-foot no-balls; progress only once release rhythm remains relaxed.",
                f"Calibrated to {bowl_ctx['label']} crease angles. {acc_reason}",
                max(8, practice_plan["breakdown"][1]["minutes"] // 2),
                acc_reason,
                "Respect spell workload caps—stop or reduce pace if shoulder or lower-back fatigue appears.",
            ),
            make_ex(
                "bowl-reflection",
                "Training reflection & progress tracking",
                "Target-hit, extras & spell reflection log",
                "Log balls bowled, target hits, extras, focus rating, reaction score, and which pre-delivery cue produced your best seam/spin release.",
                f"Monitors accuracy and discipline trends for your {bowl_ctx['label']} {fmt} plan.",
                practice_plan["breakdown"][4]["minutes"],
                "Linking objective target-hit counts with subjective feel refines consistent execution.",
                "Monitor soreness and workload carefully across consecutive bowling days.",
            ),
        ]

    # All-rounder: dedicated dual-discipline integration without exceeding safe load
    switch_reason = area_map["role_switching"]["evidence"] if "role_switching" in area_map else area_map.get("dual_load_pacing", {}).get("evidence", f"Supports seamless batting-bowling transitions in {fmt}.")
    bat_reason = area_map["strike_rotation"]["evidence"] if "strike_rotation" in area_map else f"Maintains crisp {bat_ctx['label']} timing alongside bowling spells."
    bowl_reason = area_map["channel_accuracy"]["evidence"] if "channel_accuracy" in area_map else f"Keeps {bowl_ctx['label']} target-zone execution sharp under dual load."
    bilat_reason = area_map["bilateral_coordination"]["evidence"] if "bilateral_coordination" in area_map else f"Balances asymmetrical demands of {bat_ctx['label']} batting and {bowl_ctx['label']} bowling."
    var_reason = area_map["variable_practice"]["evidence"] if "variable_practice" in area_map else f"Builds adaptable motor switching between reactive batting and proactive bowling."
    img_reason = area_map["mental_imagery"]["evidence"] if "mental_imagery" in area_map else f"Separates batting and bowling mental scripts cleanly."
    react_reason = area_map["reaction_speed"]["evidence"] if "reaction_speed" in area_map else f"Sharpens decision speed across both disciplines. {goal_note}"

    return [
        make_ex(
            "all-bilateral",
            "Bilateral coordination",
            "Dual-role cross-lateral balance & shoulder care",
            "Combine non-dominant hand-eye wall catches with single-leg deceleration hops to balance rotational forces from both batting and bowling.",
            f"Batting: {bat_ctx['bilateral_cue']} Bowling: {bowl_ctx['bilateral_cue']}",
            practice_plan["breakdown"][0]["minutes"],
            bilat_reason,
            "Keep movements controlled and symmetrical; avoid overloading the dominant bowling shoulder.",
        ),
        make_ex(
            "all-variable",
            "Motor learning & variable practice",
            "Alternating batting-bowling micro-blocks",
            "Alternate 12-ball variable batting sets with 6-ball varied-target bowling overs, separated by a 90-second hydration and posture reset.",
            f"Combines {bat_ctx['label']} cue tracking with {bowl_ctx['label']} line variations.",
            practice_plan["breakdown"][1]["minutes"],
            var_reason,
            "Preserve your natural techniques in both skills—use reset pauses so fatigue does not blur mechanics.",
        ),
        make_ex(
            "all-imagery",
            "Mental imagery & visualisation",
            "Two-channel role-switch visualisation",
            "Spend 3 minutes visualising batting gap options, take a deep reset breath, then spend 3 minutes visualising bowling target cones.",
            f"{bat_ctx['imagery_cue']} Then shift to: {bowl_ctx['imagery_cue']}",
            max(4, practice_plan["breakdown"][3]["minutes"] // 2),
            img_reason,
            "Keep mental scripts distinct so bowling thoughts do not carry into batting guard and vice versa.",
        ),
        make_ex(
            "all-focus",
            "Focus & concentration",
            "60-second discipline-switch reset routine",
            "Practice a deliberate sensory reset (3 slow breaths + verbal cue word) whenever transitioning from bowling spells to batting preparation.",
            f"Built for {fmt} all-rounders balancing {bat_ctx['label']} and {bowl_ctx['label']} roles.",
            max(4, practice_plan["breakdown"][3]["minutes"] - max(4, practice_plan["breakdown"][3]["minutes"] // 2)),
            switch_reason,
            "Use short hydration and breathing pauses rather than rushing straight from spell to pads.",
        ),
        make_ex(
            "all-reaction",
            "Reaction & decision-making",
            "Rapid role-cue & field-read drill",
            "Alternate reaction slip/reflex catches with late-cue batting calls and late-movement bowling target adjustments.",
            f"{bat_ctx['tracking_cue']} {bowl_ctx['tactical_cue']}",
            practice_plan["breakdown"][2]["minutes"],
            react_reason,
            "Prioritise clean footwork and safe joint alignment under speed.",
        ),
        make_ex(
            "all-progressive",
            "Repetition & progressive skill challenges",
            f"{level} match-impact all-round challenge",
            "Complete one high-focus 12-ball batting finish target followed by one 12-ball bowling containment block at >=65% target accuracy.",
            f"Integrates {bat_reason} and {bowl_reason}",
            max(8, practice_plan["breakdown"][1]["minutes"] // 2),
            bat_reason,
            "Cap total high-intensity balls if perceived effort exceeds 8/10 to protect form and joints.",
        ),
        make_ex(
            "all-reflection",
            "Training reflection & progress tracking",
            "Dual-discipline workload & cue reflection",
            "Log batting numbers, bowling target hits, effort, confidence, and how smoothly you switched focus between skills today.",
            f"Tracks combined progress across {bat_ctx['label']} batting and {bowl_ctx['label']} bowling.",
            practice_plan["breakdown"][4]["minutes"],
            "Tracking both disciplines prevents hidden fatigue and highlights which skill needs priority tomorrow.",
            "Balance weekly volume across batting, bowling, and rest days.",
        ),
    ]


def compute_weekly_progress(sessions, practice_plan, today=None):
    """Calculate 7-day progress, week-over-week deltas, and daily series for charts."""
    ref_today = today or date.today()
    week_start = ref_today - timedelta(days=6)
    prev_start = ref_today - timedelta(days=13)
    prev_end = ref_today - timedelta(days=7)

    this_week = []
    prev_week = []
    by_day = {}

    for offset in range(7):
        d = week_start + timedelta(days=offset)
        iso = d.isoformat()
        by_day[iso] = {
            "date": iso,
            "label": d.strftime("%a"),
            "minutes": 0,
            "sessions": 0,
            "focusValues": [],
            "reactionValues": [],
            "imageryMinutes": 0,
        }

    for session in sessions:
        raw_date = str(session.get("session_date") or "")[:10]
        try:
            s_date = date.fromisoformat(raw_date)
        except ValueError:
            continue
        if week_start <= s_date <= ref_today:
            this_week.append(session)
            bucket = by_day[s_date.isoformat()]
            bucket["minutes"] += int(session.get("duration_minutes") or 0)
            bucket["sessions"] += 1
            bucket["imageryMinutes"] += int(session.get("imagery_minutes") or 0)
            if session.get("focus_rating") is not None:
                bucket["focusValues"].append(float(session["focus_rating"]))
            if session.get("reaction_score") is not None:
                bucket["reactionValues"].append(float(session["reaction_score"]))
        elif prev_start <= s_date <= prev_end:
            prev_week.append(session)

    total_minutes = sum(int(s.get("duration_minutes") or 0) for s in this_week)
    weekly_target = practice_plan["weeklyTargetMinutes"]
    adherence_pct = min(100, round((total_minutes / weekly_target) * 100)) if weekly_target > 0 else 0

    avg_focus = _mean([_safe_float(s.get("focus_rating")) for s in this_week])
    prev_focus = _mean([_safe_float(s.get("focus_rating")) for s in prev_week])
    avg_reaction = _mean([_safe_float(s.get("reaction_score")) for s in this_week])
    prev_reaction = _mean([_safe_float(s.get("reaction_score")) for s in prev_week])
    avg_confidence = _mean([_safe_float(s.get("confidence_after")) for s in this_week])

    daily_series = []
    for iso in sorted(by_day.keys()):
        item = by_day[iso]
        daily_series.append({
            "date": item["date"],
            "label": item["label"],
            "minutes": item["minutes"],
            "sessions": item["sessions"],
            "imageryMinutes": item["imageryMinutes"],
            "focus": _mean(item["focusValues"]),
            "reaction": _mean(item["reactionValues"]),
        })

    return {
        "period": {"start": week_start.isoformat(), "end": ref_today.isoformat()},
        "sessionsCompleted": len(this_week),
        "previousWeekSessions": len(prev_week),
        "totalMinutes": total_minutes,
        "weeklyTargetMinutes": weekly_target,
        "adherencePct": adherence_pct,
        "bilateralSessions": sum(1 for s in this_week if s.get("bilateral_drill_completed")),
        "variablePracticeSessions": sum(1 for s in this_week if s.get("variable_practice_used")),
        "totalImageryMinutes": sum(int(s.get("imagery_minutes") or 0) for s in this_week),
        "averageFocus": avg_focus,
        "focusDelta": round(avg_focus - prev_focus, 2) if avg_focus is not None and prev_focus is not None else None,
        "averageReaction": avg_reaction,
        "reactionDelta": round(avg_reaction - prev_reaction, 2) if avg_reaction is not None and prev_reaction is not None else None,
        "averageConfidence": avg_confidence,
        "dailySeries": daily_series,
    }


def build_personalized_feedback(profile, summary, improvement_areas, difficulty_info, practice_plan, weekly_progress, sklearn_analysis):
    """Create deterministic, personalized training feedback referencing recorded player data."""
    role = profile["role"]
    fmt = profile["preferredFormat"]
    style_desc = (
        f"{profile['battingHandedness']} batter"
        if role == "Batter"
        else f"{profile['bowlingArm']} bowler"
        if role == "Bowler"
        else f"{profile['battingHandedness']} & {profile['bowlingArm']} all-rounder"
    )

    lines = [
        f"Plan tailored for your {profile['experienceLevel']} {fmt} profile as a {style_desc} at {difficulty_info['level']} intensity ({practice_plan['totalMinutes']} min/day)."
    ]

    if profile["trainingGoal"]:
        lines.append(f"Primary training goal: \"{profile['trainingGoal']}\".")

    top_area = improvement_areas[0] if improvement_areas else None
    if top_area:
        lines.append(f"Priority improvement area: {top_area['title']} — {top_area['evidence']}")

    if weekly_progress["sessionsCompleted"] > 0:
        lines.append(
            f"Weekly progress: {weekly_progress['sessionsCompleted']} session(s) and {weekly_progress['totalMinutes']} min logged "
            f"({weekly_progress['adherencePct']}% of your {weekly_progress['weeklyTargetMinutes']} min weekly target)."
        )
    else:
        lines.append("Log your first training session and post-session reflection to start tracking weekly focus, reaction, and skill transfer.")

    driver_model = sklearn_analysis.get("driverModel", {})
    if driver_model.get("status") == "evaluated" and driver_model.get("topDrivers"):
        top_driver = driver_model["topDrivers"][0]
        lines.append(
            f"Scikit-learn pattern check across {driver_model['availableRows']} sessions highlights \"{top_driver['feature']}\" "
            f"(importance {top_driver['importance']}) as your strongest predictor of post-session confidence."
        )

    return {
        "headline": f"{role} Neuro-Motor Feedback · {difficulty_info['level']} Phase",
        "summary": " ".join(lines),
        "highlights": lines,
        "safetyPrinciple": (
            "All handedness and bowling-arm adaptations respect equal cognitive potential across right-, left-, "
            "and ambidextrous/switch profiles and support your natural biomechanics safely."
        ),
    }


def generate_neuro_cricket_overview(raw_profile, matches, sessions, habits, checkins, today=None):
    """Orchestrate the full Neuroplasticity-Based Cricket Training & Personalised Advice payload."""
    profile = normalize_cricket_profile(raw_profile)
    summary = compute_performance_summary(matches, sessions, habits, checkins)
    sklearn_analysis = analyze_training_patterns_with_sklearn(matches, sessions)
    improvement_areas = identify_improvement_areas(profile, summary, sklearn_analysis)
    difficulty_info = compute_difficulty_level(profile, summary)
    practice_plan = compute_daily_practice_plan(profile, summary, difficulty_info)
    exercises = build_personalized_exercises(profile, improvement_areas, difficulty_info, practice_plan)
    weekly_progress = compute_weekly_progress(sessions, practice_plan, today=today)
    feedback = build_personalized_feedback(
        profile, summary, improvement_areas, difficulty_info, practice_plan, weekly_progress, sklearn_analysis
    )

    return {
        "module": "Neuroplasticity-Based Cricket Training and Personalised Advice",
        "profile": profile,
        "performanceSummary": summary,
        "improvementAreas": improvement_areas,
        "recommendedExercises": exercises,
        "dailyPractice": practice_plan,
        "difficulty": difficulty_info,
        "weeklyProgress": weekly_progress,
        "personalizedFeedback": feedback,
        "mlAnalysis": sklearn_analysis,
        "domains": list(NEURO_DOMAINS),
        "disclaimer": DISCLAIMER_TEXT,
    }
