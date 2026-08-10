# Demand Forecast Platform — Frontend

React + Vite + Tailwind CSS frontend for the Demand Forecast Analytics Platform FastAPI backend.

## Setup

```bash
npm install
npm run dev
```

The dev server runs on http://localhost:5173 and proxies `/api/*` requests to the backend at
`http://127.0.0.1:8000` (configured in `vite.config.js`). Make sure the FastAPI backend is
running before starting the frontend.

## Build

```bash
npm run build
```

Output goes to `dist/`. If you deploy the frontend separately from the backend (not on the same
origin), update `vite.config.js`'s proxy target, or point `src/api/client.js`'s `baseURL` at your
backend's full URL, and make sure the backend's CORS `allow_origins` includes your frontend's
origin (see `app/main.py`).

## Structure

- `src/api/` — one file per backend module (auth, datasets, preprocessing, eda, ml, forecast,
  anomaly, dashboard), each a thin wrapper around the matching FastAPI routes.
- `src/context/AuthContext.jsx` — JWT auth state, persisted to `localStorage`.
- `src/components/` — shared layout and UI primitives (Button, Input, Card, Tabs, etc.).
- `src/pages/` — one page per route. `pages/dataset/` holds the Dataset Detail sub-tabs
  (Preview, Preprocess, EDA, Train, Anomalies); `pages/model/` holds the Model Detail sub-tabs
  (Predict, Forecast).

## Notes

- Login uses the OAuth2 password flow your backend's `/api/auth/login` expects
  (`application/x-www-form-urlencoded` with `username`/`password` fields).
- The Predict form sends feature values as typed text; numeric-looking values are sent as
  numbers, everything else as strings, matching what `/api/models/{id}/predict` now accepts
  for categorical features.
- JWT tokens expire after the backend's `ACCESS_TOKEN_EXPIRE_MINUTES` (60 min by default) — the
  app auto-redirects to `/login` on a 401.
