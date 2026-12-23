# VEYRA — Fashion Without Barriers

An inclusive and sustainable AI fashion platform built for **HackTheFashion Global'26** (**Fashion for Everyone** track).

Veyra connects retail, resale, rental, adaptive clothing, and inclusive sizing through one central intelligence engine. Its core USP, **"The Closest Yes"**, explains what could make a garment suitable instead of simply rejecting it.

> **Current Status:** Task T4 (Shared Data Schemas & API Contracts) — SQLAlchemy models (`garments`, `garment_listings`, `user_profiles`, `wardrobe_items`, `schema_versions`), Pydantic validation schemas, recommendation/try-on/tailor-card contracts, and shared docs in `docs/DATA_MODELS.md` and `docs/API_CONTRACTS.md`.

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

## Privacy and Responsible Use

- Only use photos of adults who have given consent.
- No images of minors.
- No deceptive, harassing, or explicit content.
- External API keys stay strictly on the backend and are never exposed to the browser or committed to the repository.
