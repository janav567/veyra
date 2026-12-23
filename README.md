# VEYRA — Fashion Without Barriers

An inclusive and sustainable AI fashion platform built for **HackTheFashion Global'26** (**Fashion for Everyone** track).

Veyra connects retail, resale, rental, adaptive clothing, and inclusive sizing through one central intelligence engine. Its core USP, **"The Closest Yes"**, explains what could make a garment suitable instead of simply rejecting it.

> **Current Status:** Task T2 (Website Framework & Shared Layout) — editorial React + Vite + Tailwind frontend with React Router DOM, modular feature folders, shared design tokens, and FastAPI backend health check preserved at `/status`.

## Tech Stack

- **Frontend:** React, Vite, JavaScript, React Router DOM, Tailwind CSS (`@tailwindcss/vite`)
- **Backend:** Python, FastAPI, Uvicorn, SQLAlchemy (prepared for SQLite)
- **Database:** SQLite
- **Future Integrations:** Clothsy AI API (virtual try-on) and a vision AI API (server-side only)

## Project Structure

```text
veyra/
├── .env.example
├── .gitignore
├── README.md
├── backend/
│   ├── requirements.txt
│   └── app/
│       ├── main.py            # FastAPI app & CORS configuration
│       ├── core/              # Settings & environment loading
│       ├── database/          # SQLite engine, Base & session dependency
│       ├── models/            # Future SQLAlchemy ORM models
│       ├── schemas/           # Pydantic request/response schemas
│       ├── routes/            # API route handlers (health endpoint)
│       ├── services/          # Future business & external API services
│       └── engines/           # Future intelligence engines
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
- Interactive API docs: `http://localhost:8000/docs`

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
