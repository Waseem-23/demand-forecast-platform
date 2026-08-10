# Predictive Analytics & Demand Forecasting Platform

End-to-end Machine Learning platform that predicts future product demand, detects sales
trends, identifies anomalies, and provides business insights using historical data.

## Status

All 9 phases complete: Auth ✅ · Datasets ✅ · Preprocessing ✅ · EDA ✅ · ML Training ✅ ·
Forecasting ✅ · Anomaly Detection ✅ · Dashboard ✅ · React Frontend ✅

Also done: security hardening ✅, automated test suite (49 tests) ✅, Postman collection ✅,
verified Docker deployment ✅, logging & monitoring ✅.

## Tech Stack
- **Backend:** FastAPI, SQLAlchemy, PostgreSQL
- **ML:** Scikit-learn, XGBoost, LightGBM, Pandas, NumPy
- **Auth:** JWT (python-jose), Passlib (bcrypt)
- **Frontend:** React (Vite), Tailwind CSS, react-router-dom, axios, recharts, lucide-react
- **Testing:** pytest, FastAPI TestClient, in-memory SQLite
- **Deployment:** Docker, Docker Compose

## Project Structure
```
demand-forecast-platform/
├── app/
│   ├── main.py                # FastAPI app entry point
│   ├── core/
│   │   ├── config.py          # Settings (env vars), insecure-secret-key guard
│   │   ├── security.py        # Password hashing, JWT
│   │   └── deps.py            # Auth dependencies / RBAC
│   ├── db/
│   │   ├── database.py        # SQLAlchemy engine/session
│   │   └── models.py          # ORM models
│   ├── schemas/                # Pydantic request/response models
│   ├── api/                    # API routers (auth, datasets, preprocessing, eda, ml,
│   │                           #  forecast, anomaly, dashboard)
│   ├── services/                # Business logic
│   └── utils/
├── frontend/                    # React + Vite + Tailwind SPA
│   └── src/
│       ├── api/                 # axios wrappers per module
│       ├── pages/                # Login, Register, Dashboard, Datasets, Models, ...
│       ├── components/
│       └── context/              # AuthContext
├── postman/
│   ├── postman_collection.json   # Full API collection (auto-captures tokens/IDs)
│   └── postman_environment.json  # baseUrl + variables for local testing
├── tests/                       # pytest suite (49 tests, in-memory SQLite)
├── uploads/                     # Uploaded datasets
├── models/                      # Saved trained model files
├── requirements.txt
├── requirements-dev.txt         # + pytest, httpx
├── Dockerfile
├── docker-compose.yml
├── .env.example
└── .env                         # not committed — copy from .env.example
```

## Setup (Local Development — Backend)

1. **Clone & create virtual environment**
   ```bash
   python -m venv venv
   source venv/bin/activate   # Windows: venv\Scripts\activate
   ```

2. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

3. **Configure environment**
   ```bash
   cp .env.example .env
   # edit .env: set DATABASE_URL/POSTGRES_PASSWORD to match your local Postgres,
   # and generate a real SECRET_KEY:
   python -c "import secrets; print(secrets.token_hex(32))"
   ```

4. **Run PostgreSQL** (or use Docker Compose — see below) and make sure a database
   named `demand_forecast_db` exists.

5. **Start the server**
   ```bash
   uvicorn app.main:app --reload
   ```

6. **Open API docs**
   - Swagger UI: http://127.0.0.1:8000/docs
   - ReDoc: http://127.0.0.1:8000/redoc

> The app refuses to start if `SECRET_KEY` is still the insecure default — set a real
> random value in `.env` (see step 3). For a throwaway local run only, you can bypass
> this with `ALLOW_INSECURE_SECRET_KEY=true`.

## Setup (Frontend)

```bash
cd frontend
npm install
npm run dev
```
Runs at http://localhost:5173 and expects the backend at http://127.0.0.1:8000 (configurable
in `frontend/src/api/client.js`). Make sure `ALLOWED_ORIGINS` in `.env` includes the
frontend's URL (already set by default).

## Setup (Docker)
```bash
docker-compose up --build
```
This builds the API image and starts both the PostgreSQL container and the API container.
Server available at http://localhost:8000/docs. Uses the same `.env` values
(`POSTGRES_PASSWORD`, `SECRET_KEY`, `ALLOWED_ORIGINS`) via docker-compose variable
substitution.

To start fresh (e.g. if you change `POSTGRES_PASSWORD` or the DB won't initialize),
wipe the old database volume first:
```bash
docker-compose down -v
docker-compose up --build
```

## Testing

```bash
pip install -r requirements-dev.txt
pytest tests/ -v
```

Tests run against an in-memory SQLite database (swapped in via `tests/conftest.py`), so they
never touch your real Postgres data. Coverage includes auth, dataset upload/preview/delete,
preprocessing, EDA, ML training + prediction (including categorical feature encoding),
forecasting, anomaly detection, and the dashboard — 49 tests across every module.

## Postman Collection

A ready-to-import collection lives in `postman/`:

1. In Postman: **Import** → select `postman/postman_collection.json` and
   `postman/postman_environment.json`.
2. Select the **"Demand Forecast Platform - Local"** environment (top-right dropdown).
3. Run **Authentication → Login** — the access token is captured automatically into a
   collection variable, and every other request inherits it.
4. **Upload Dataset**, **Train Models**, **Create Forecast**, and **Detect Anomalies** also
   auto-capture their resulting IDs (`dataset_id`, `model_id`, `forecast_id`, `anomaly_id`)
   so requests further down the collection work without manual copy-pasting.

## Logging & Monitoring
- Every request is access-logged with method, path, status code, and latency
  (`app.requests` logger).
- Any unhandled/unexpected error is caught, logged with a full traceback, and turned into a
  generic `500` response instead of leaking internals to the client.
- Logs go to both the console (visible via `uvicorn`/`docker logs`) and a rotating file at
  `logs/app.log` (5 MB per file, 3 backups kept). Override the directory with the `LOG_DIR`
  env var.

## Security Notes
- `SECRET_KEY` must be a real random value in production — the app refuses to boot with
  the placeholder default (see `app/core/config.py` / `app/main.py`).
- CORS is restricted to the origins listed in `ALLOWED_ORIGINS` (not `*`).
- Passwords are hashed with bcrypt (via passlib); JWTs expire after
  `ACCESS_TOKEN_EXPIRE_MINUTES` (default 60).
- `.env` is not committed; only `.env.example` (with placeholder values) is tracked.

## Authentication Module

| Method | Endpoint             | Description                          | Access        |
|--------|-----------------------|---------------------------------------|---------------|
| POST   | `/api/auth/register`  | Register a new user (admin/analyst)   | Public        |
| POST   | `/api/auth/login`     | Login, returns JWT access token       | Public        |
| GET    | `/api/auth/me`        | Get current logged-in user profile    | Authenticated |

**Roles:** `admin`, `analyst` — enforced via `require_admin` / `require_analyst_or_admin`
dependencies in `app/core/deps.py`.

### Example: Register
```bash
curl -X POST http://127.0.0.1:8000/api/auth/register \
  -H "Content-Type: application/json" \
  -d '{"full_name":"Ali Khan","email":"ali@example.com","password":"secret123","role":"admin"}'
```

### Example: Login
```bash
curl -X POST http://127.0.0.1:8000/api/auth/login \
  -H "Content-Type: application/x-www-form-urlencoded" \
  -d "username=ali@example.com&password=secret123"
```
Use the returned `access_token` as a Bearer token for protected endpoints.

## Dataset Management Module

| Method | Endpoint                          | Description                              | Access             |
|--------|-------------------------------------|--------------------------------------------|--------------------|
| POST   | `/api/datasets/upload`              | Upload a CSV/Excel dataset                  | Analyst/Admin      |
| GET    | `/api/datasets`                     | List your datasets (paginated)              | Authenticated      |
| GET    | `/api/datasets/{id}`                | Get dataset metadata                        | Owner/Admin        |
| GET    | `/api/datasets/{id}/preview`        | Preview rows + column dtypes + data quality  | Owner/Admin        |
| DELETE | `/api/datasets/{id}`                | Delete a dataset                            | Owner/Admin        |

**Features:**
- Accepts `.csv`, `.xlsx`, `.xls` files
- Automatically detects **missing values per column** and **duplicate rows** on upload
- **Versioning**: uploading a file with the same name as an existing dataset (same owner)
  automatically increments the version number
- Preview endpoint returns column data types, row/column counts, and a configurable number
  of sample rows (`?rows=10`)

### Example: Upload a Dataset
```bash
curl -X POST http://127.0.0.1:8000/api/datasets/upload \
  -H "Authorization: Bearer YOUR_ACCESS_TOKEN" \
  -F "file=@sample_sales.csv"
```

## Data Preprocessing Module

| Method | Endpoint                         | Description                                     | Access        |
|--------|-------------------------------------|----------------------------------------------------|---------------|
| POST   | `/api/datasets/{id}/preprocess`     | Run a configurable preprocessing pipeline           | Analyst/Admin |

The endpoint reads the original dataset, applies the requested steps in this order, and
saves the result as a **new versioned dataset** (so raw data is never overwritten):

1. **Feature Selection** — drop unwanted columns
2. **Missing Value Handling** — `mean`, `median`, `mode`, `fill_zero`, or `drop_rows`
3. **Outlier Detection** — `iqr` or `zscore` method; `flag` (report only) or `remove` rows
4. **Feature Encoding** — `label` encoding or `onehot` encoding for categorical columns
5. **Feature Scaling** — `standard` (z-score) or `minmax` normalization

### Example Request Body
```json
{
  "missing_values": { "enabled": true, "strategy": "mean" },
  "outliers": { "enabled": true, "method": "iqr", "action": "flag" },
  "encoding": { "enabled": true, "strategy": "label" },
  "scaling": { "enabled": true, "strategy": "standard" },
  "feature_selection": { "enabled": false }
}
```
Every sub-section is optional — omit or set `"enabled": false` to skip that step. Use the
`columns` field inside any config to target specific columns instead of all applicable ones.

## Exploratory Data Analysis Module

| Method | Endpoint                                | Description                                          | Access        |
|--------|---------------------------------------------|-----------------------------------------------------------|---------------|
| GET    | `/api/datasets/{id}/eda/summary`            | Data summary: column types, counts, statistics             | Authenticated |
| GET    | `/api/datasets/{id}/eda/correlation`        | Correlation matrix for numeric columns + top pairs          | Authenticated |
| GET    | `/api/datasets/{id}/eda/distribution`       | Histogram buckets (numeric) / value counts (categorical)    | Authenticated |
| GET    | `/api/datasets/{id}/eda/trends`             | Daily trend + day-of-week/month seasonal patterns            | Authenticated |

**Features:**
- Columns are automatically classified as numeric, categorical, or datetime
- **Summary** returns count/mean/std/min/quartiles/max for numeric columns, and unique
  value counts + most frequent value for categorical columns
- **Correlation** returns the full matrix plus the top 5 strongest relationships
- **Distribution** supports a configurable number of histogram bins (`?bins=10`)
- **Trends** auto-detects the date column (or accepts `?date_column=name`) and aggregates
  up to 3 numeric metrics by day, plus day-of-week and month seasonal averages

## Machine Learning Module

| Method | Endpoint                             | Description                                       | Access        |
|--------|------------------------------------------|-------------------------------------------------------|---------------|
| POST   | `/api/datasets/{id}/train`               | Train & compare multiple regression models              | Analyst/Admin |
| GET    | `/api/models`                            | List trained models (optionally `?dataset_id=`)          | Authenticated |
| GET    | `/api/models/{model_id}`                 | Get one model's details/metrics                          | Authenticated |
| POST   | `/api/models/{model_id}/predict`         | Predict using a trained model                             | Authenticated |
| DELETE | `/api/models/{model_id}`                 | Delete a trained model                                    | Analyst/Admin |

**Algorithms supported:** Linear Regression, Random Forest, XGBoost, LightGBM, Decision
Tree, Gradient Boosting — all trained and compared in a single request.

**What happens on `/train`:**
1. Date columns are auto-encoded to Unix timestamps; text/categorical columns are
   label-encoded, and the encoding map is saved with the model
2. Data is split into train/test sets (`test_size`, default 20%)
3. Each requested algorithm is trained and evaluated: **MAE, MSE, RMSE, R² Score**
4. Feature importance (or coefficients for linear models) is extracted where available
5. Optional hyperparameter tuning via `GridSearchCV` + 3-fold cross-validation
   (`"tune_hyperparameters": true`)
6. The **best model** (highest R²) is automatically flagged (`is_best_model: true`) and
   every trained model is saved to disk + the database for later predictions

**Categorical predictions:** `/predict` accepts either the raw category label (e.g.
`"product": "Widget A"`) or its numeric code — raw labels are automatically translated using
the encoding map saved at training time, so you don't need to know the internal codes.

### Example: Train & Compare Models
```bash
curl -X POST http://127.0.0.1:8000/api/datasets/1/train \
  -H "Authorization: Bearer YOUR_ACCESS_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "target_column": "revenue",
    "feature_columns": ["product", "category", "region", "units_sold", "price"],
    "algorithms": ["linear_regression", "random_forest"],
    "test_size": 0.2,
    "tune_hyperparameters": false
  }'
```

### Example: Predict
```bash
curl -X POST http://127.0.0.1:8000/api/models/1/predict \
  -H "Authorization: Bearer YOUR_ACCESS_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"features": {"product": "Widget A", "category": "Electronics", "region": "North", "units_sold": 50, "price": 25}}'
```
Feature values must match the exact feature columns the model was trained on (see the
`feature_columns` field in the training response).

## Forecasting Module

| Method | Endpoint                          | Description                                | Access        |
|--------|--------------------------------------|-----------------------------------------------|---------------|
| POST   | `/api/models/{model_id}/forecast`    | Generate a future demand forecast              | Analyst/Admin |
| GET    | `/api/forecasts`                     | List forecasts (optionally `?model_id=`)        | Authenticated |
| GET    | `/api/forecasts/{forecast_id}`       | Get one forecast's full detail                  | Authenticated |
| DELETE | `/api/forecasts/{forecast_id}`       | Delete a forecast                               | Analyst/Admin |

**Features:**
- Horizon of **7, 30, or 90 days** ahead of the dataset's last date
- Optional `filters` to forecast a specific slice (e.g. `{"product": "Widget A"}`) instead
  of all rows aggregated together
- Returns both historical actuals and forecasted points with lower/upper confidence bounds

### Example: Create a Forecast
```bash
curl -X POST http://127.0.0.1:8000/api/models/1/forecast \
  -H "Authorization: Bearer YOUR_ACCESS_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"horizon_days": 30, "date_column": "date"}'
```

## Anomaly Detection Module

| Method | Endpoint                                    | Description                              | Access        |
|--------|--------------------------------------------------|---------------------------------------------|---------------|
| POST   | `/api/datasets/{id}/detect-anomalies`             | Run anomaly detection on a dataset             | Analyst/Admin |
| GET    | `/api/datasets/{id}/anomalies`                    | List anomaly runs for a dataset                | Authenticated |
| GET    | `/api/anomalies/{anomaly_id}`                     | Get one anomaly run's full detail              | Authenticated |
| DELETE | `/api/anomalies/{anomaly_id}`                     | Delete an anomaly run                          | Analyst/Admin |

**Methods supported:** `isolation_forest` (ML-based, uses `contamination`), `zscore`
(uses `threshold`, std-deviations from the mean), `iqr` (interquartile range).

### Example: Detect Anomalies
```bash
curl -X POST http://127.0.0.1:8000/api/datasets/1/detect-anomalies \
  -H "Authorization: Bearer YOUR_ACCESS_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"columns": ["units_sold", "price", "revenue"], "method": "isolation_forest", "contamination": 0.05}'
```

## Dashboard Module

| Method | Endpoint                  | Description                                                | Access        |
|--------|------------------------------|-----------------------------------------------------------------|---------------|
| GET    | `/api/dashboard/summary`     | Counts + most recent datasets/models/forecasts/anomaly runs       | Authenticated |
| GET    | `/api/dashboard/activity`    | Paginated activity feed                                           | Authenticated |

All results are scoped to the logged-in user (owner-scoped), except where the user's role
grants broader access.

## Roadmap / Optional Enhancements
- [x] Dataset management (upload, preview, versioning, missing/duplicate detection)
- [x] Preprocessing pipeline
- [x] EDA reports
- [x] ML model training & comparison
- [x] Demand forecasting
- [x] Anomaly detection
- [x] Business dashboard APIs
- [x] React frontend
- [x] Security hardening (secret key guard, CORS restriction, credential handling)
- [x] Automated test suite
- [x] Postman collection
- [x] Docker deployment verified
- [x] Logging & monitoring (structured logs, request tracing)
- [ ] Bonus: SHAP explainability, AutoML, email reports, CI/CD pipeline

## Notes
- If you see a `password cannot be longer than 72 bytes` error from passlib, ensure
  `bcrypt==3.2.2` is installed (newer bcrypt 4.x has a known incompatibility with
  passlib 1.7.4's internal self-test).
- If `docker-compose up` fails with `database "demand_forecast_db" does not exist`, an old
  Postgres data volume is left over from a previous run. Fix with
  `docker-compose down -v && docker-compose up --build`.
