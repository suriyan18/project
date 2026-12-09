# Software Requirements Specification

## 1. Introduction

MindMotion AI is a responsive multi-user platform for integrated wellbeing and physical performance monitoring.

## 2. Functional Requirements

- FR-01: Register and authenticate users with bcrypt hashing.
- FR-02: Allow multiple category selections.
- FR-03: Protect profile and data APIs by session and ownership.
- FR-04: View Student, Employee, Athlete and Individual dashboards.
- FR-05: Record/edit/delete habits and wellbeing check-ins.
- FR-06: Record/edit/delete activities and cricket matches.
- FR-07: Calculate running pace, cricket strike rate and economy.
- FR-08: Produce daily, weekly and monthly reports.
- FR-09: Generate rule-based and ML-supported insights without diagnosis.
- FR-10: Logout and invalidate the active session.

## 3. Non-Functional Requirements

- Responsive React UI.
- Secure password storage.
- Clear loading, empty and error states.
- Real database operations.
- Data privacy boundaries.
- Input validation.
- Chronological train/test data splitting.
- No fabricated participant data or model metrics.

## 4. ML Requirements

- Target: next recorded mood.
- Features: sleep, quality, hydration, exercise, breaks, energy, concentration, activity duration and distance.
- Supervised threshold: at least 12 complete observations.
- Clustering threshold: at least 8 observations and two varying features.
- Metrics: MAE, RMSE and R².
- Baseline: training-period mean mood.

## 5. Limitations

- MySQL installer was not completed; SQLite is the verified development database.
- ML availability depends on sufficient real user records.
- Recommendations are guidance and not medical advice.
- No medical, neurological or diagnostic claim is made.
