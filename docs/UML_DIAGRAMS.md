# MindMotion AI UML Diagrams

## Use-Case Diagram

```mermaid
flowchart LR
  Guest((Guest)) --> Register
  Guest --> Login
  User((Authenticated user)) --> ManageProfile
  User --> SelectCategories
  User --> TrackHabits
  User --> CheckWellbeing
  User --> TrackActivities
  User --> TrackCricket
  User --> ViewDashboards
  User --> ViewReports
  User --> ViewAIInsights
  User --> Logout

  Register[Register account]
  Login[Login]
  ManageProfile[Manage profile]
  SelectCategories[Select categories]
  TrackHabits[Track habits]
  CheckWellbeing[Submit wellbeing check-in]
  TrackActivities[Create/edit/delete activities]
  TrackCricket[Create/edit/delete cricket records]
  ViewDashboards[View category dashboards]
  ViewReports[View period reports]
  ViewAIInsights[View real-record insights]
  Logout[Logout]
```

## Tracking Activity Diagram

```mermaid
flowchart TD
  A[Open tracking page] --> B[Choose habits or check-in]
  B --> C[Enter optional/required fields]
  C --> D{Input valid?}
  D -- No --> E[Show validation error]
  E --> C
  D -- Yes --> F[Send protected API request]
  F --> G{Record belongs to user?}
  G -- No --> H[Reject/404]
  G -- Yes --> I[Save or update date record]
  I --> J[Reload history and charts]
```

## Authentication Sequence

```mermaid
sequenceDiagram
  participant U as User
  participant R as React
  participant F as Flask
  participant DB as Database

  U->>R: Enter credentials
  R->>F: POST /api/auth/login
  F->>DB: Find user by email
  DB-->>F: User record
  F->>F: Verify bcrypt password
  F-->>R: User JSON + HttpOnly session
  R->>R: Redirect to selected dashboard
```

## AI Insights Sequence

```mermaid
sequenceDiagram
  participant U as User
  participant R as React
  participant F as Flask
  participant ML as Pandas/Scikit-learn
  participant DB as Database

  U->>R: Open AI Insights
  R->>F: GET /api/insights
  F->>DB: Load user's habits/check-ins/activities
  DB-->>F: Real records
  F->>ML: Clean, merge and evaluate
  ML-->>F: Insufficient-data notice or metrics/clusters
  F-->>R: Trends, explanations and recommendations
```
