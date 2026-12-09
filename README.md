# MindMotion AI

MindMotion AI is a multi-user wellbeing and physical performance platform.

## Phase 1 scope

- React/Vite professional homepage
- Flask application factory and API health endpoint
- SQLAlchemy database health check
- `mindmotion_db` MySQL schema bootstrap
- CORS configuration and environment templates

## Phase 2 authentication

- User registration and login
- bcrypt password hashing
- HttpOnly signed Flask sessions
- Protected profile APIs
- Multi-category account selection
- Profile editing and logout

## Frontend routes

- `/` — homepage
- `/register` — create account
- `/login` — sign in
- `/profile` — protected profile management

## Backend routes

- `POST /api/auth/register`
- `POST /api/auth/login`
- `POST /api/auth/logout`
- `GET /api/auth/me`
- `PUT /api/profile`
- `GET /api/categories`

## Phase 3 dashboards

- `/dashboard/student`
- `/dashboard/employee`
- `/dashboard/athlete`
- `/dashboard/individual`

The dashboard API is `GET /api/dashboard/<category>` and only returns dashboards selected on the authenticated account.

## Phase 4 habit and wellbeing tracking

Protected frontend route:

- `/tracking`

Protected API routes:

- `GET /api/tracking/habits`
- `POST /api/tracking/habits`
- `DELETE /api/tracking/habits/<id>`
- `GET /api/tracking/check-ins`
- `POST /api/tracking/check-ins`
- `DELETE /api/tracking/check-ins/<id>`

Apply `database/phase4_migration.sql` before running Phase 4 against MySQL.

The entries are private to the authenticated user. Check-in ratings are optional and no medical diagnosis is produced.

## Phase 5 physical and sports tracking

Protected frontend route:

- `/sports`

Protected API routes:

- `GET/POST /api/physical/activities`
- `DELETE /api/physical/activities/<id>`
- `GET/POST /api/physical/cricket/profile`
- `GET/POST /api/physical/cricket/matches`
- `DELETE /api/physical/cricket/matches/<id>`
- `GET /api/physical/summary`

Running pace is calculated as duration divided by distance. Cricket strike rate and economy are calculated only with valid denominators.

Apply `database/phase5_migration.sql` for MySQL installations. The SQLite development database receives compatible table upgrades at startup.

## Phase 6 AI and recommendations

Protected frontend route:

- `/insights`

Protected API:

- `GET /api/insights`

The pipeline uses real rows from habits, wellbeing check-ins and activities. Supervised models require at least 12 usable chronological observations. K-Means requires at least 8 observations and at least two varying features.

Implemented methods:

- Decision Tree Regressor
- Random Forest Regressor
- K-Means clustering
- Training-period mean mood rule baseline
- Chronological 80/20 train/test split
- MAE, RMSE and R² evaluation

Insights do not diagnose conditions and are not generated from synthetic participant data.

Apply `database/phase6_migration.sql` for MySQL recommendation storage.

## Phase 7 reports and final integration

Protected frontend route:

- `/reports`

Protected API:

- `GET /api/reports?period=daily`
- `GET /api/reports?period=weekly`
- `GET /api/reports?period=monthly`

Reports summarize only authenticated-user records and contain no forecasts or fabricated results.

## Documentation

- `docs/ARCHITECTURE.md`
- `docs/DATABASE_ER.md`
- `docs/UML_DIAGRAMS.md`
- `docs/SRS.md`
- `docs/TEST_CASES.md`
- `docs/TEST_RESULTS.md`
- `docs/FINAL_REPORT.md`

## Final verification

- Frontend build and lint pass.
- Complete backend suite: 20 tests passed.
- Live Flask health: database connected.
- Live report periods: daily, weekly and monthly returned successfully.
- MySQL live integration remains pending because MySQL 8.4 installation requires interactive administrator setup.

## Prerequisites

- Node.js 24+
- Python 3.12+
- MySQL 8.4 LTS
- npm

## Frontend setup

```powershell
cd frontend
npm install
npm run dev
```

Open `http://localhost:5173`.

## Backend setup

Install Python 3.12 from an approved source, open a new terminal, then run:

```powershell
cd backend
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
Copy-Item .env.example .env
python run.py
```

The API is available at `http://localhost:5000`. The health endpoint is `/api/health`.

## MySQL setup

Start MySQL 8.4 and run:

```powershell
mysql -u root -p < database\schema.sql
```

Create a local application account:

```sql
CREATE USER 'mindmotion'@'localhost' IDENTIFIED BY 'change-me';
GRANT ALL PRIVILEGES ON mindmotion_db.* TO 'mindmotion'@'localhost';
FLUSH PRIVILEGES;
```

Update `backend/.env` with the real credentials. Never commit `.env` or real passwords.

## Backend tests

```powershell
cd backend
.\.venv\Scripts\Activate.ps1
pytest -q
```

The test suite uses an isolated SQLite database and verifies registration, login, profile updates, category storage, validation and protected-session logout behavior.

## Dashboard tests

```powershell
cd backend
.\.venv\Scripts\Activate.ps1
pytest -q
```

The dashboard test suite verifies all four category routes, category authorization, authentication protection and empty-data response structures.

## Development order

Phase 1 and Phase 2 are implemented. Confirmation is required before Phase 3 dashboards begin. Phase 4 tracking APIs are documented, and migration steps are provided.
