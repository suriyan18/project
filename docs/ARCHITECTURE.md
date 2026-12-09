# MindMotion AI Architecture

## System Architecture

```mermaid
flowchart LR
  U[User browser] --> R[React 19 / Vite]
  R -->|JSON + HttpOnly session cookie| F[Flask REST API]
  F --> A[Authentication / Authorization]
  F --> D[Dashboard services]
  F --> T[Tracking routes]
  F --> P[Physical and cricket routes]
  F --> I[ML insights service]
  F --> G[Reports route]
  D --> DB[(MySQL 8.4 / SQLite development)]
  T --> DB
  P --> DB
  I --> DB
  G --> DB
  I --> M[Pandas / NumPy / Scikit-learn]
```

## Component Responsibilities

- React: routing, protected pages, forms, charts and loading/error states.
- Flask: app factory, sessions, route authorization and validation.
- SQLAlchemy: database access abstraction.
- SQLite: local development fallback.
- MySQL: target production database.
- Scikit-learn: supervised comparison and K-Means exploration.
- Recharts: interactive frontend charts.

## Security Boundaries

- Passwords are bcrypt-hashed.
- Sessions use HttpOnly signed Flask cookies.
- Protected APIs check the authenticated user ID.
- Category dashboards verify category membership.
- Record CRUD queries include `user_id` ownership conditions.

## Data Flow

1. React sends credentialed JSON requests.
2. Flask validates inputs and session ownership.
3. SQLAlchemy/SQL reads or writes user records.
4. ML routes merge real habit, check-in and activity records.
5. React displays only returned real trends, recommendations and summary values.
