# MindMotion AI Test Cases

| ID | Area | Procedure | Expected | Observed |
|---|---|---|---|---|
| TC-01 | Registration | Submit valid details and categories | 201 + account/session | Passed |
| TC-02 | Duplicate email | Register existing email | 409 | Passed |
| TC-03 | Login | Submit valid credentials | 200 + user | Passed |
| TC-04 | Invalid login | Submit invalid credentials | 401 | Passed |
| TC-05 | Logout | POST logout for authenticated session | 200 + session cleared | Passed |
| TC-06 | Protected route | GET profile without session | 401 | Passed |
| TC-07 | Category dashboard | Request selected category | 200 | Passed |
| TC-08 | Category privacy | Request unselected category | 403 | Passed |
| TC-09 | Habit create/edit | Save same date twice | 200 + updated record | Passed |
| TC-10 | Habit delete | Delete owned record | 200 | Passed |
| TC-11 | Check-in validation | Submit mood 99 | 400 | Passed |
| TC-12 | Activity pace | 30 min / 5 km | 6.0 min/km | Passed |
| TC-13 | Cricket strike rate | 75 runs / 50 balls | 150.0 | Passed |
| TC-14 | Cricket economy | 28 runs / 4 overs | 7.0 | Passed |
| TC-15 | Physical delete | Delete owned activity | 200 | Passed/live observed |
| TC-16 | Cricket delete | Delete owned match | 200 | Passed/live observed |
| TC-17 | Insufficient ML data | Fewer than 12 usable rows | No evaluation claimed | Passed |
| TC-18 | Chronological ML split | 12 rows | 9 training / 3 test | Passed |
| TC-19 | Rule baseline | Compare mean baseline | MAE/RMSE/R² returned | Passed smoke test |
| TC-20 | K-Means | 12 varied records | 2 or 3 groups or insufficient-data notice | Passed |
| TC-21 | Daily report | Authenticated account, daily period | 200 summary | Passed live |
| TC-22 | Weekly report | Authenticated account, weekly period | 200 summary | Passed live |
| TC-23 | Monthly report | Authenticated account, monthly period | 200 summary | Passed live |
| TC-24 | Anonymous report | No session | 401 | Passed |
