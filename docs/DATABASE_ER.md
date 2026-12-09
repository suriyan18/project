# MindMotion AI Database ER Diagram

```mermaid
erDiagram
  USERS ||--o| PROFILES : has
  USERS ||--o{ USER_CATEGORIES : assigns
  CATEGORIES ||--o{ USER_CATEGORIES : includes
  USERS ||--o{ DAILY_CHECK_INS : records
  USERS ||--o{ HABITS : records
  USERS ||--o{ ACTIVITIES : performs
  USERS ||--o{ SPORTS_RECORDS : owns
  USERS ||--o{ GOALS : creates
  USERS ||--o{ RECOMMENDATIONS : receives
  USERS ||--o| CRICKET_PROFILES : has
  USERS ||--o{ CRICKET_MATCHES : records

  USERS {
    bigint id PK
    varchar email UK
    varchar password_hash
    varchar full_name
    boolean is_active
  }
  PROFILES {
    bigint id PK
    bigint user_id FK UK
    date date_of_birth
    varchar timezone
    varchar primary_goal
  }
  CATEGORIES {
    int id PK
    varchar name UK
  }
  DAILY_CHECK_INS {
    bigint id PK
    bigint user_id FK
    date check_in_date
    tinyint mood
    tinyint stress
    tinyint energy
    tinyint concentration
  }
  HABITS {
    bigint id PK
    bigint user_id FK
    date habit_date
    decimal sleep_hours
    decimal hydration_liters
  }
  ACTIVITIES {
    bigint id PK
    bigint user_id FK
    varchar activity_type
    date activity_date
    decimal distance_km
  }
  CRICKET_MATCHES {
    bigint id PK
    bigint user_id FK
    date match_date
    varchar opponent
    decimal strike_rate
    decimal economy_rate
  }
  RECOMMENDATIONS {
    bigint id PK
    bigint user_id FK
    varchar recommendation_text
    varchar source_type
  }
```
