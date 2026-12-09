from datetime import date

import numpy as np
import pandas as pd
from sklearn.cluster import KMeans
from sklearn.ensemble import RandomForestRegressor
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from sklearn.preprocessing import StandardScaler
from sklearn.tree import DecisionTreeRegressor


def safe_mean(frame, column):
    if column not in frame:
        return None
    values = pd.to_numeric(frame[column], errors="coerce").dropna()
    if values.empty:
        return None
    return round(float(values.mean()), 1)


FEATURE_COLUMNS = [
    "sleep_hours", "sleep_quality", "hydration_liters", "exercise_minutes",
    "breaks_count", "energy", "concentration", "activity_minutes", "distance_km",
]


def build_personal_dataset(habits, checkins, activities):
    frames = []

    if habits:
        frames.append(pd.DataFrame(habits).rename(columns={"habit_date": "date"}))
    if checkins:
        frames.append(pd.DataFrame(checkins).rename(columns={"check_in_date": "date"}))
    if activities:
        activity_frame = pd.DataFrame(activities)
        if "started_at" in activity_frame:
            activity_frame["date"] = pd.to_datetime(activity_frame["started_at"], errors="coerce").dt.strftime("%Y-%m-%d")
        elif "activity_date" in activity_frame:
            activity_frame["date"] = activity_frame["activity_date"]
        activity_frame = activity_frame.rename(columns={"duration_minutes": "activity_minutes", "distance_km": "distance_km"})
        grouped = activity_frame.groupby("date", as_index=False).agg(
            activity_minutes=("activity_minutes", "sum"),
            distance_km=("distance_km", "sum"),
        )
        frames.append(grouped)

    if not frames:
        return pd.DataFrame()

    frame = None
    for candidate in frames:
        if candidate is None or candidate.empty:
            continue
        candidate = candidate.copy()
        candidate["date"] = pd.to_datetime(candidate["date"], errors="coerce")
        candidate = candidate.dropna(subset=["date"])
        if frame is None:
            frame = candidate
        else:
            frame = frame.merge(candidate, on="date", how="outer")

    if frame is None:
        return pd.DataFrame()

    frame = frame.sort_values("date")
    for column in FEATURE_COLUMNS:
        if column not in frame:
            frame[column] = np.nan

    frame[FEATURE_COLUMNS] = frame[FEATURE_COLUMNS].apply(pd.to_numeric, errors="coerce")
    frame["mood"] = pd.to_numeric(frame.get("mood"), errors="coerce")
    frame["stress"] = pd.to_numeric(frame.get("stress"), errors="coerce")

    frame[FEATURE_COLUMNS] = frame[FEATURE_COLUMNS].fillna(frame[FEATURE_COLUMNS].median())
    frame = frame.dropna(subset=["mood"])
    if frame.empty:
        return frame

    frame["next_mood"] = frame["mood"].shift(-1)
    frame = frame.dropna(subset=["next_mood"])
    return frame.reset_index(drop=True)


def evaluate_personal_models(dataset):
    if len(dataset) < 12:
        return {
            "status": "insufficient_data",
            "minimumRequiredRows": 12,
            "availableRows": len(dataset),
            "message": "At least 12 complete chronological observations are needed before supervised models are reliable.",
        }

    X = dataset[FEATURE_COLUMNS].copy()
    y = dataset["next_mood"]

    split = max(2, int(len(dataset) * 0.8))
    if split >= len(dataset) or len(dataset) - split < 2:
        return {
            "status": "insufficient_data",
            "minimumRequiredRows": 12,
            "availableRows": len(dataset),
            "message": "A chronological training/test split requires at least 12 observations.",
        }

    X_train, X_test = X.iloc[:split], X.iloc[split:] 
    y_train, y_test = y.iloc[:split], y.iloc[split:] 

    models = {
        "DecisionTree": DecisionTreeRegressor(max_depth=4, min_samples_leaf=2, random_state=42),
        "RandomForest": RandomForestRegressor(n_estimators=100, max_depth=5, min_samples_leaf=2, random_state=42),
    }

    evaluations = {}
    for name, model in models.items():
        model.fit(X_train, y_train)
        predictions = model.predict(X_test)
        evaluations[name] = {
            "mae": round(float(mean_absolute_error(y_test, predictions)), 3),
            "rmse": round(float(np.sqrt(mean_squared_error(y_test, predictions))), 3),
            "r2": round(float(r2_score(y_test, predictions)), 3) if len(y_test) >= 2 else None,
        }

    rule_predictions = np.full(len(y_test), y_train.mean())
    baseline = {
        "mae": round(float(mean_absolute_error(y_test, rule_predictions)), 3),
        "rmse": round(float(np.sqrt(mean_squared_error(y_test, rule_predictions))), 3),
        "r2": round(float(r2_score(y_test, rule_predictions)), 3) if len(y_test) >= 2 else None,
        "description": "Training-period mean mood baseline",
    }

    return {
        "status": "evaluated",
        "target": "Next recorded mood rating",
        "features": FEATURE_COLUMNS,
        "trainingRows": len(X_train),
        "testingRows": len(X_test),
        "models": evaluations,
        "ruleBaseline": baseline,
        "splitMethod": "Chronological 80/20 split",
    }


def identify_clusters(dataset):
    available = [column for column in ("sleep_hours", "exercise_minutes", "energy", "concentration") if column in dataset]
    if len(dataset) < 8:
        return {"status": "insufficient_data", "availableRows": len(dataset), "message": "At least 8 observations are needed for K-Means pattern grouping."}

    cluster_source = dataset[available].apply(pd.to_numeric, errors="coerce")
    cluster_source = cluster_source.dropna(axis=1, how="all")
    for column in cluster_source:
        median = cluster_source[column].median()
        cluster_source[column] = cluster_source[column].fillna(median)

    cluster_source = cluster_source.loc[:, cluster_source.nunique(dropna=True) > 1]
    if cluster_source.shape[1] < 2:
        return {"status": "insufficient_data", "availableRows": len(dataset), "message": "At least two varying pattern features are needed for K-Means."}

    scaler = StandardScaler()
    scaled = scaler.fit_transform(cluster_source)
    cluster_count = 3 if len(dataset) >= 12 else 2
    model = KMeans(n_clusters=cluster_count, random_state=42, n_init=10)
    labels = model.fit_predict(scaled)

    result = []
    for label in range(cluster_count):
        group = dataset.iloc[np.where(labels == label)[0]]
        result.append({
            "cluster": label + 1,
            "observations": int(len(group)),
            "averageSleepHours": safe_mean(group, "sleep_hours"),
            "averageExerciseMinutes": safe_mean(group, "exercise_minutes"),
            "averageEnergy": safe_mean(group, "energy"),
            "averageConcentration": safe_mean(group, "concentration"),
        })

    return {"status": "explored", "features": available, "clusterCount": cluster_count, "clusters": result}


def generate_recommendations(dataset, category):
    recommendations = []

    if dataset.empty:
        return [{
            "title": "Start with one daily habit",
            "suggestion": "Record sleep, hydration and one wellbeing rating on the Tracking page.",
            "reason": "No historical entries are available yet, so no personal trend can be identified.",
            "source": "Rule-based baseline",
            "category": category,
        }]

    sleep = pd.to_numeric(dataset.get("sleep_hours"), errors="coerce")
    exercise = pd.to_numeric(dataset.get("exercise_minutes"), errors="coerce")
    hydration = pd.to_numeric(dataset.get("hydration_liters"), errors="coerce")
    stress = pd.to_numeric(dataset.get("stress"), errors="coerce")
    concentration = pd.to_numeric(dataset.get("concentration"), errors="coerce")
    energy = pd.to_numeric(dataset.get("energy"), errors="coerce")

    if sleep.notna().any() and sleep.mean() < 7:
        recommendations.append({"title": "Review your sleep routine", "suggestion": "Keep a consistent bedtime and allow enough time for sleep.", "reason": f"Your recorded average is {sleep.mean():.1f} hours per night.", "source": "Rule-based baseline", "category": category})

    if exercise.notna().any() and exercise.mean() < 30:
        recommendations.append({"title": "Add short movement breaks", "suggestion": "Try a manageable 10–20 minute walk or workout and build gradually.", "reason": f"Your recorded average exercise duration is {exercise.mean():.0f} minutes.", "source": "Rule-based baseline", "category": category})

    if hydration.notna().any() and hydration.mean() < 2:
        recommendations.append({"title": "Check daily hydration", "suggestion": "Keep water visible and record water intake throughout the day.", "reason": f"Your recorded average is {hydration.mean():.1f} litres.", "source": "Rule-based baseline", "category": category})

    if concentration.notna().any() and concentration.mean() < 6:
        recommendations.append({"title": "Protect one focus period", "suggestion": "Schedule a short distraction-free block and take planned breaks afterwards.", "reason": f"Your average recorded concentration is {concentration.mean():.1f}/10.", "source": "Rule-based baseline", "category": category})

    if stress.notna().any() and stress.mean() >= 7:
        recommendations.append({"title": "Add a deliberate recovery pause", "suggestion": "Use a short breathing or reflection session at a consistent time.", "reason": f"Your average recorded stress is {stress.mean():.1f}/10.", "source": "Rule-based baseline", "category": category})

    if energy.notna().any() and energy.mean() < 6:
        recommendations.append({"title": "Review recovery and pacing", "suggestion": "Reduce unnecessary schedule load where possible and compare energy after rest and movement.", "reason": f"Your average recorded energy is {energy.mean():.1f}/10.", "source": "Rule-based baseline", "category": category})

    if len(dataset) >= 12:
        recent = dataset.tail(7)
        earlier = dataset.iloc[:-7] if len(dataset) > 7 else dataset
        sleep_recent = pd.to_numeric(recent.get("sleep_hours"), errors="coerce").mean()
        sleep_earlier = pd.to_numeric(earlier.get("sleep_hours"), errors="coerce").mean()
        if pd.notna(sleep_recent) and pd.notna(sleep_earlier) and sleep_recent < sleep_earlier - 0.5:
            recommendations.append({"title": "Notice a recent sleep change", "suggestion": "Compare recent bedtime and wake-time patterns to identify a change in routine.", "reason": "Recent sleep averages are at least 0.5 hours lower than earlier observations.", "source": "Historical trend", "category": category})

    if not recommendations:
        recommendations.append({"title": "Maintain your current routine", "suggestion": "Continue recording consistent habits and compare recent weeks for changes.", "reason": "No concerning pattern exceeded the transparent thresholds in your recorded data.", "source": "Rule-based baseline", "category": category})

    return recommendations[:6]
