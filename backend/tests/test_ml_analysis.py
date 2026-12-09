import pandas as pd

from app.services.ml_analysis import (
    build_personal_dataset,
    evaluate_personal_models,
    generate_recommendations,
    identify_clusters,
)


def test_insufficient_real_data_is_not_evaluated():
    habits = [{"habit_date":"2026-10-01","sleep_hours":7,"exercise_minutes":20,"energy":6,"concentration":6}]
    checkins = [{"check_in_date":"2026-10-01","mood":7,"stress":4,"energy":6,"concentration":6}]

    dataset = build_personal_dataset(habits, checkins, [])
    evaluation = evaluate_personal_models(dataset)

    assert evaluation["status"] == "insufficient_data"
    assert evaluation["availableRows"] == 0


def test_personal_models_use_chronological_split_and_rule_baseline():
    habits = [{"habit_date":f"2026-10-{day:02d}","sleep_hours":6.5+(day%5)*0.4,"exercise_minutes":15+(day%4)*15,"energy":5+(day%4),"concentration":5+(day%4)} for day in range(1,14)]
    checkins = [{"check_in_date":f"2026-10-{day:02d}","mood":4+(day%6),"stress":5+(day%4),"energy":5+(day%4),"concentration":5+(day%4)} for day in range(1,14)]

    dataset = build_personal_dataset(habits, checkins, [])
    evaluation = evaluate_personal_models(dataset)

    assert evaluation["status"] == "evaluated"
    assert evaluation["trainingRows"] == 9
    assert evaluation["testingRows"] == 3
    assert set(evaluation["models"]) == {"DecisionTree", "RandomForest"}
    assert "ruleBaseline" in evaluation
    assert evaluation["splitMethod"] == "Chronological 80/20 split"


def test_kmeans_handles_real_observation_variation():
    rows = []
    for day in range(1,13):
        rows.append({"sleep_hours":6.5+(day%4)*0.5,"exercise_minutes":15+(day%3)*15,"energy":5+(day%4),"concentration":5+(day%3),"mood":4+(day%5),"next_mood":5+(day%5),"date":pd.Timestamp("2026-10-01")+pd.Timedelta(days=day)})

    dataset = pd.DataFrame(rows)
    result = identify_clusters(dataset)

    assert result["status"] in ("explored", "insufficient_data")
    if result["status"] == "explored":
        assert result["clusterCount"] in (2, 3)


def test_rule_recommendations_are_explanatory_and_category_scoped():
    dataset = pd.DataFrame({"sleep_hours":[6.0]*12,"exercise_minutes":[20]*12,"hydration_liters":[1.5]*12,"stress":[8.0]*12,"concentration":[5.0]*12,"energy":[5.0]*12,"mood":[5.0]*12,"next_mood":[5.0]*12})

    recommendations = generate_recommendations(dataset, "Student")

    assert recommendations
    assert all(item["category"] == "Student" for item in recommendations)
    assert all(item["reason"] for item in recommendations)
