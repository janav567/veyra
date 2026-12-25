# VEYRA — Fashion Without Barriers

An inclusive and sustainable AI fashion platform built for **HackTheFashion Global'26** (**Fashion for Everyone** track).

Veyra connects retail, resale, rental, adaptive clothing, and inclusive sizing through one central intelligence engine. Its core USP, **"The Closest Yes"**, explains what could make a garment suitable instead of simply rejecting it.

> **Current Status:** Tasks J1–J6 — Deterministic upper-body garment evaluation (`POST /api/evaluate`), Gemini vision attribute extraction with manual fallback (`POST /api/analysis/garment`), browser-only `localStorage` dressing profile (`/profile`), upload/confirm/evaluate journey (`/discover`), Clothsy AI backend-only virtual try-on (`/try-on`, `MOCK_TRYON` + caching + caps), and ranking/comparison/tailor cards (`/compare`).

## Documentation

- [Shared Data Models](docs/DATA_MODELS.md) — Entities, ER diagram, units (`cm`, `INR`), unknown vs negative conventions, and safe migration strategy
- [Shared API Contracts](docs/API_CONTRACTS.md) — Implemented vs planned endpoints, example payloads, error envelope, and two-developer ownership split

## Tech Stack

- **Frontend:** React, Vite, JavaScript, React Router DOM, Tailwind CSS (`@tailwindcss/vite`)
- **Backend:** Python, FastAPI, Uvicorn, SQLAlchemy (SQLite), pytest, httpx
- **Database:** SQLite (`backend/data/veyra.db`, gitignored; created automatically on startup)
- **Future Integrations:** Clothsy AI API (virtual try-on) and a vision AI API (server-side only, optional placeholders)

## Project Structure

```text
veyra/
├── .env.example
├── .gitignore
├── README.md
├── backend/
│   ├── requirements.txt
│   ├── tests/                 # pytest suite (health, DB, CORS, errors, config)
│   └── app/
│       ├── main.py            # FastAPI app factory, lifespan init_db, CORS & logging
│       ├── core/              # Settings, structured logging, error handlers
│       ├── database/          # SQLite engine, session dependency, init_db & health check
│       ├── models/            # Shared ORM export registry (final schemas in T4)
│       ├── schemas/           # Common error & health Pydantic schemas
│       ├── routes/            # Health routes (/api/health, /api/health/db) & central router
│       ├── services/          # Shared service layer placeholder
│       ├── engines/           # Shared intelligence engine placeholder
│       ├── utils/             # Shared utility helpers (consistent DB path resolution)
│       └── features/          # Parallel-friendly backend feature modules
│           ├── profiles/      # User profiles
│           ├── garments/      # Garment catalogue
│           ├── marketplace/   # Retail, resale & rental
│           ├── wardrobe/      # Personal wardrobe
│           ├── adaptation/    # Adaptive clothing & alterations
│           ├── analysis/      # Garment analysis (future vision AI)
│           ├── recommendations/ # Recommendation engine ('The Closest Yes')
│           └── try_on/        # Virtual try-on (future Clothsy AI)
└── frontend/
    ├── index.html
    ├── package.json
    ├── vite.config.js
    └── src/
        ├── App.jsx            # BrowserRouter entry
        ├── index.css          # Tailwind v4 + @theme design tokens
        ├── main.jsx           # React entry point
        ├── styles/
        │   └── tokens.css     # Shared CSS custom properties
        ├── config/
        │   └── navigation.js  # Single source of truth for routes & nav links
        ├── routes/
        │   └── AppRoutes.jsx  # Application route table
        ├── components/
        │   ├── layout/        # Layout, Navbar, Footer, ScrollToTop
        │   └── ui/            # Button, Card, Badge, PageHeader, Loading/Empty/Error, Icons
        ├── features/          # Parallel-friendly feature modules
        │   ├── discovery/     # /discover
        │   ├── marketplace/   # /shop, /resale, /rental, /compare, /product/:id
        │   ├── adaptation/    # /adapt
        │   ├── wardrobe/      # /wardrobe
        │   ├── profile/       # /profile
        │   └── try-on/        # /try-on
        ├── pages/             # Shared top-level pages (Home, Status, NotFound)
        ├── services/          # API client helpers
        ├── hooks/             # Custom React hooks
        └── context/           # React context providers
```

## Local Setup

### Prerequisites

- Node.js (v18+) and npm
- Python (3.11+ recommended)

### 1. Environment Variables

Copy `.env.example` if you want to override defaults:

```bash
cp .env.example backend/.env
```

For frontend API base URL overrides, create `frontend/.env` with only public `VITE_` variables:

```env
VITE_API_BASE_URL=http://localhost:8000
```

Never place API keys in `frontend/.env` or commit `.env` files to Git.

### 2. Backend Setup

```bash
cd backend
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

### 3. Frontend Setup

```bash
cd frontend
npm install
```

## Running the App Locally

Run backend and frontend in two separate terminals:

**Terminal 1 — Backend (http://localhost:8000):**

```bash
cd backend
source venv/bin/activate
uvicorn app.main:app --reload --port 8000
```

- Health endpoint: `http://localhost:8000/api/health`
- Database health endpoint: `http://localhost:8000/api/health/db`
- Interactive API docs: `http://localhost:8000/docs`

**Run Backend Tests:**

```bash
cd backend
source venv/bin/activate
pytest -v
```

**Terminal 2 — Frontend (http://localhost:5173):**

```bash
cd frontend
npm run dev
```

Open `http://localhost:5173` to see **VEYRA — Fashion Without Barriers** and the live backend connection status.

## Build Frontend

```bash
cd frontend
npm run build
```

## Environment Variables

See `.env.example` for all supported variables. Copy to `backend/.env` for backend settings and `frontend/.env` for public `VITE_*` variables only:

| Variable | Side | Default | Purpose |
| --- | --- | --- | --- |
| `GEMINI_API_KEY` | Backend only | Unset | Optional Gemini API key for `/api/analysis/garment`. Falls back to manual entry when unset. |
| `GEMINI_MODEL` | Backend only | `gemini-2.5-flash` | Gemini model name for photo attribute detection. |
| `CLOTHSY_API_KEY` | Backend only | Unset | Clothsy AI API key. Never exposed to the browser or logged. |
| `CLOTHSY_API_BASE_URL` | Backend only | `https://api.clothsyai.fabricvton.com/api/v1` | Clothsy AI REST base URL. |
| `CLOTHSY_POLL_INTERVAL_SECONDS` | Backend only | `2.5` | Poll interval (seconds) for `GET /tryons/{id}`. |
| `CLOTHSY_POLL_TIMEOUT_SECONDS` | Backend only | `90` | Maximum poll duration before timing out. |
| `MOCK_TRYON` | Backend only | `false` (`true` in `.env.example`) | Returns clearly labelled mock SVG previews without calling Clothsy or spending credits. |
| `TRYON_DAILY_LIMIT` | Backend only | `20` | Global daily cap on live Clothsy calls (cache hits and mock mode do not count). |
| `TRYON_VISITOR_DAILY_LIMIT` | Backend only | `5` | Per-visitor daily cap on live Clothsy calls. |
| `TRYON_STORAGE_DIR` | Backend only | `./data/try_on` | Gitignored folder for cached uploads, downloaded results, and usage counters. |
| `VITE_API_BASE_URL` | Frontend | `http://localhost:8000` | Public backend base URL. |

## Sample Journey (No API Keys or Credits Needed)

You can walk through the entire journey **Profile -> Analyze -> Discover -> Compare & Tailor Card -> Try-On** with zero API keys and zero Clothsy credits:

1. Open `/profile`, enter optional measurements, dressing needs, implanted device status, and budget, and click **Save & Choose Garment**.
2. On `/analyze` (or `/analyze?sample=1`), click **Load Sample Garment (No API Key)** or upload a JPEG/PNG photo (`POST /api/analysis/garment`, with automatic manual fallback when `GEMINI_API_KEY` is unset).
3. Review/edit the detected attributes, optionally mark **"I already own this garment"**, check `user_confirmed`, and click **Confirm & Find Matches**.
4. On `/discover`, inspect ranked matches across **Adapt Existing**, **Pre-owned**, **Rent**, and **Buy New** (with **"The Closest Yes"** alteration callouts and separate **Excluded options**), select up to 3 options, and open `/compare`.
5. On `/compare`, compare up to 3 finalists side by side, optionally upload a consenting-adult photo once for 1-click Try-On (or **Preview Try-On (0 Credits)**), open/copy/download a **Tailor Card**, or test demo-only **Simulate Buy / Rent / Reserve** actions.

## Clothsy AI Usage & Limitations

- **Server-side only:** `CLOTHSY_API_KEY` is read strictly on the backend and is never sent to the browser or logged.
- **Image requirements:** JPEG or PNG only, max 4 MB per image. Person photos must clearly show one consenting adult (explicit checkbox required).
- **Idempotency & caching:** Create requests send an `Idempotency-Key` and `consent: true`. Results are cached by SHA-256 hash of `(person_image, garment_image, normalized_title)` so repeats spend 0 credits.
- **Expiring links:** Clothsy `resultUrl` links expire after 24 hours, so the backend downloads raw bytes immediately (preserving Clothsy's XMP AI content label) and serves them from gitignored local storage.
- **Preview vs. fit:** Every try-on result is labelled *"AI-generated appearance preview, not a fit check"*. For alterations, any preview shows the **original garment** and is only valid if the change is hidden. Use the deterministic J2 evaluator for fit, dressing ease, and budget.

## One-Host Deployment

FastAPI serves the built React app (`frontend/dist/`), seeds the 20 sample garments on startup (safe across ephemeral disk wipes using committed `sample-images/` placeholders), and handles browser refreshes on client routes.

1. **Build command:**
   ```bash
   cd frontend && npm ci && npm run build && cd ../backend && pip install -r requirements.txt
   ```
2. **Start command:**
   ```bash
   cd backend && uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8000}
   ```
3. **Environment variables on your host:**
   - `ENVIRONMENT=production`
   - `MOCK_TRYON=true` (or `false` if using live Clothsy credits)
   - `GEMINI_API_KEY` (optional; manual entry fallback when omitted)
   - `CLOTHSY_API_KEY` (required only when `MOCK_TRYON=false`)
   - `TRYON_DAILY_LIMIT=20`, `TRYON_VISITOR_DAILY_LIMIT=5`

### Actions Requiring Your Account
- **Hosting provider account** (e.g., Render, Railway, Fly.io): create the web service and set the secret env vars above.
- **Google AI Studio account** (optional): generate `GEMINI_API_KEY` for live garment photo analysis.
- **Clothsy AI account** (optional, when `MOCK_TRYON=false`): generate `CLOTHSY_API_KEY` and manage credits.

## Privacy and Responsible Use

- Only use photos of adults who have given consent.
- No images of minors.
- No deceptive, harassing, or explicit content.
- External API keys stay strictly on the backend and are never exposed to the browser or committed to the repository.
