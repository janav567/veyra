# VEYRA — Fashion Without Barriers (Submission)

## Project Description & Track

- **Project Name:** VEYRA — Fashion Without Barriers
- **Hackathon / Track:** HackTheFashion Global'26 — **Fashion for Everyone**
- **One-Line Summary:** A full-stack inclusive and circular fashion assistant that evaluates upper-body garments across **own**, **pre-owned**, **rental**, and **new** routes for size ease, dressing accessibility, safe alterations, and total budget — with backend-only AI photo attribute detection and virtual try-on previews.

---

## Problem Statement

Online clothing discovery relies on inconsistent brand size labels (`S` / `M` / `L`) and rarely surfaces practical dressing-access details such as opening type, closure type, neckline restriction, or fabric stretch. People who dress one-handed, have limited grip strength, have limited overhead reach, or have an implanted medical device (where magnets are unsafe) are often forced to guess whether a garment will work or whether a simple tailoring change could make an existing or pre-owned piece wearable. Meanwhile, standard virtual try-on demos do not separate **appearance previews** from **physical fit and safety checks**.

---

## Implemented Features (Verified Working)

### 1. Browser-Only Dressing Profile (`/profile`)
- Captures optional body measurements in centimetres (`chest_cm`, `bust_cm`, `waist_cm`, `shoulder_cm`), dressing needs (`one_handed_dressing`, `limited_grip`, `limited_overhead_reach`), implanted medical device status (`yes` / `no` / `unknown`), and INR purchase/rental budgets.
- Stored exclusively in browser `localStorage` (`veyra.dressingProfile.v1`) and sent inline per evaluation request — **never stored in SQLite**.
- Built with large (`min-h-[52px]`), one-handed, keyboard-accessible radio pill groups (`OptionGroup`).

### 2. Deterministic Upper-Body Evaluation Engine (`POST /api/evaluate`)
- **Size Ease (`garment - body` in cm):** Evaluates chest (with `bust_cm` fallback), waist (`< 4` tight, `4–16` fits, `> 16` loose), and shoulder (`< -1` tight, `-1–3` fits, `> 3` loose) using centralized heuristic thresholds in `evaluation_config.py`. Missing measurements return `unknown`.
- **Dressing Ease:** Evaluates `closure_type`, `opening_type`, `neckline_type`, and `stretch` (plus `closure_position` and `implanted_device` safety) against `one_handed_dressing`, `limited_grip`, and `limited_overhead_reach`, returning `easy`, `needs_change`, `blocked`, or `unknown` with plain-language reasons for each factor.
- **Safe Alteration Suggestions:** Suggests alterations with sample INR cost estimates only when `alterations_allowed` is `true` — **never for rentals** (`channel=rental` or `route=rental`) and **never suggesting magnets** when `implanted_device` is `yes` or `unknown`.
- **Budget Check:** Compares listing price or rental fee plus sample alteration cost against the user's purchase or rental budget, while showing **rental security deposits separately**.

### 3. Seeded Sample Catalogue & Listings API (`GET /api/listings`, `GET /api/listings/{id}`, `GET /api/sample-images/{filename}`)
- **Sample Data Notice:** The database is idempotently seeded on startup (`backend/app/database/seed.py`) with **20 sample upper-body garments** (7 shirts, 7 kurtas/`ethnic_wear`, 6 jackets) across `own` (5), `preowned` (5), `rental` (5), and `new` (5) routes (`is_sample=true`), paired with committed SVG placeholder images in `sample-images/`.
- All sample listings are explicitly labelled **Sample Listing** in the UI and `is_sample: true` in API payloads.

### 4. Four-Route Discover Results Board (`/discover`)
- Fetches real seeded listings from `GET /api/listings` and evaluates every item live through `POST /api/evaluate` using the browser `localStorage` profile.
- Route filters (`All routes`, `Own`, `Pre-owned`, `Rental`, `New`) synced with `?route=` query parameters; legacy `/shop`, `/resale`, and `/rental` routes redirect to `/discover?route=...`.
- Separates **Matching options** from **Excluded options** (`blocked`, `tight`, `over` budget) with plain-language exclusion reasons.
- Lets users select up to **3 options** and pass their IDs to `/compare?ids=...`.
- **Simulated Actions Notice:** Includes clearly labelled **demo-only** buttons (**Simulate Buy (Demo)**, **Simulate Rent (Demo)**, **Simulate Reserve (Demo)**) that update local session UI state only — **no real payments, orders, or user accounts exist**.

### 5. Side-by-Side Compare & Tailor Card (`/compare`)
- Compares a target reference style (`category`, `colour`, `neckline_type`) against up to **3 options** ranked via `POST /api/recommendations/rank` (exclusions separated with reasons, unknowns kept and flagged, ranked by style similarity then total INR cost).
- Generates a **Tailor Card** (`TailorCard.jsx`) showing garment name, size, change needed, dressing reason, sample INR cost estimate, implanted-device/magnet safety note, and **Copy** / **Download (.txt)** actions.
- Explicitly states whenever alterations apply: *"Alteration preview shows the original garment; it is only valid if the change is hidden."*

### 6. Gemini Garment Photo Analysis (`POST /api/analysis/garment`)
- Accepts JPEG/PNG images (max 4 MB) and calls the Gemini REST API server-side (with automatic retries on transient `429`/`500`/`502`/`503` errors) to detect `category`, `colour`, `opening_type`, `closure_type`, `neckline_type`, `stretch`, and per-field confidence (`0.0–1.0`), coercing low-confidence fields (`< 0.5`) to `unknown` and **never guessing measurements from the photo**.
- Automatically falls back to manual entry (`manual_fallback`) if `GEMINI_API_KEY` is unset or retries are exhausted.

### 7. One-Host Deployment (`backend/app/main.py`)
- FastAPI serves the built React app (`frontend/dist/`), seeds the 20 sample garments idempotently on startup (resilient to ephemeral disk wipes using committed `sample-images/` placeholders), and supports browser refresh on client routes without breaking `/api/*` JSON 404 responses.

---

## Clothsy AI Usage

- **Backend-Only Integration:** `CLOTHSY_API_KEY` is read strictly from server environment variables (`backend/app/features/try_on/service.py`) and is never sent to the browser or logged.
- **Endpoints Used:**
  1. `POST /api/v1/images` (`multipart/form-data`) to upload person and garment JPEG/PNG files (max 4 MB each).
  2. `POST /api/v1/tryons` with `Authorization: Bearer ...`, `Idempotency-Key`, `title`, and `consent: true` (enforced by a required consenting-adult checkbox on `/try-on` and `/compare`).
  3. `GET /api/v1/tryons/{id}` polled every `2.5` seconds up to a configurable timeout (`90s` default).
- **Result Caching & Expiry Handling:** Because Clothsy `resultUrl` links expire after 24 hours, the backend downloads raw result bytes unmodified (preserving Clothsy's XMP AI content label) to gitignored local storage and caches results by SHA-256 hash of `(person_bytes, garment_bytes, normalized_title)` so repeated previews cost 0 credits.
- **Cost & Abuse Safeguards:** Supports `MOCK_TRYON=true` (clearly labelled local SVG mock previews spending 0 credits) and configurable daily (`TRYON_DAILY_LIMIT=20`) and per-visitor (`TRYON_VISITOR_DAILY_LIMIT=5`) live-call caps, with automatic quota release on non-billable errors or failed jobs.
- **On-Demand Only & AI Labelling:** On `/compare`, Try-On runs only when explicitly clicked by the user (with a 0-credit saved sample preview option). Every result is labelled *"AI-generated appearance preview, not a fit check"*.

---

## Real-World Value

- **Practical Dressing Autonomy:** Helps people who need one-handed fastenings, low-grip closures, or non-overhead openings evaluate garments before purchasing or renting — and safely prevents magnetic closure recommendations when an implanted device is reported or unconfirmed.
- **Circular & Actionable ("The Closest Yes"):** Instead of a binary rejection, explains *why* a pre-owned or owned garment is a near-match and provides a concrete, copyable/downloadable Tailor Card with a sample cost estimate.
- **Privacy-Preserving by Design:** Keeps sensitive dressing needs and `implanted_device` status in the user's browser `localStorage` rather than a central database.

---

## Limitations

- **Sample Catalogue & Heuristic Thresholds:** The 20 seeded garments use placeholder SVG illustrations and sample INR prices/deposits; size ease thresholds and alteration cost estimates are heuristics that require in-person tailor confirmation.
- **Upper-Body Scope:** Deterministic size and dressing rules currently support upper-body garments (`shirt`, `top`, `dress`, `jacket`, `blazer`, `coat`, `outerwear`, `knitwear`, `ethnic_wear`, `co_ord`, `jumpsuit`, `other`); lower-body categories (`trousers`, `skirt`) are rejected with `400 unsupported_garment_category`.
- **Simulated Commerce:** Buy, rent, and reserve buttons on `/discover` are **demo-only** UI simulations with no payment gateway, checkout, or user accounts.
- **Try-On Is Visual Only:** Virtual try-on previews are AI-generated appearance previews, not physical fit checks, and alteration previews show the original garment (valid only if the modification is hidden).
- **No Unfinished Modules Exposed:** Unfinished placeholder modules (`/adapt`, `/wardrobe`, `/product/:id`) are hidden from navigation and redirected to `/discover`.

---

## Testing Instructions

All automated backend tests use mocks/in-memory or temp SQLite databases and spend **zero** Gemini or Clothsy credits.

### 1. Run Backend Test Suite (128 tests)
```bash
cd backend
source venv/bin/activate
pytest -v
```

### 2. Run Idempotent Seed Script Standalone
```bash
cd backend
./venv/bin/python -m app.database.seed
```

### 3. Build Frontend Production Bundle
```bash
cd frontend
npm ci
npm run build
```

### 4. Run One-Host App Locally (No API Keys Required)
```bash
# From backend/ with MOCK_TRYON=true (default in .env.example)
MOCK_TRYON=true ./venv/bin/uvicorn app.main:app --host 0.0.0.0 --port 8000
```
Open `http://localhost:8000` and walk through: `/profile` → `/discover` → `/compare` → **View Tailor Card** → `/try-on`.

---

## Screenshot Checklist

1. **`/profile` (Desktop & Mobile ~375px):** Body measurements, large one-handed dressing toggles, `implanted_device` safety check, INR budgets, and browser-only `localStorage` privacy notice.
2. **`/discover` (All Routes + Route Filter):** Real seeded listings showing `Own` / `Pre-owned` / `Rental` / `New` badges, INR prices + separate rental deposits, live J2 `Size` / `Dressing` / `Budget` verdicts, **Simulate Buy/Rent/Reserve (Demo)** status message, and **Excluded options** section with reasons.
3. **`/compare` (Reference + Up to 3 Options):** Side-by-side comparison grid showing style similarity, flagged unknowns, alteration preview notice (*"only valid if the change is hidden"*), and **Run Try-On (Optional)** button.
4. **Tailor Card (Expanded on `/compare`):** Shows garment, change needed, plain-language reason, sample cost, safety note, and **Copy Tailor Card** / **Download (.txt)** buttons.
5. **`/try-on` (Mock or Live Preview):** Consented adult upload form, `MOCK_TRYON` / quota banner, and result labelled *"AI-generated appearance preview, not a fit check"*.

---

## 2:45 Video Script

- **0:00 – 0:20 | Problem & Hook**
  - Visual: Show `/home` briefly, then `/profile`.
  - Narration: *"Standard clothing sizes don't tell you if a shirt fits your shoulders, if you can fasten it one-handed, or if a magnetic closure is safe with a medical implant. VEYRA evaluates upper-body garments across own, pre-owned, rental, and new routes for size ease, dressing ease, safe alterations, and budget."*
- **0:20 – 0:45 | Browser-Only Profile (`/profile`)**
  - Visual: Enter chest 96 cm, waist 82 cm, shoulder 42 cm; select `Yes` for one-handed dressing and limited grip; leave implanted device as `Not sure`; set INR 2,500 purchase / INR 900 rental budget; click **Save Profile Locally**.
  - Narration: *"All dressing needs and implanted-device status stay in your browser's localStorage — never saved to a database — and controls are large and keyboard-accessible for one-handed use."*
- **0:45 – 1:25 | Live Results Board (`/discover`)**
  - Visual: Open `/discover`, show route filter pills (`All routes`, `Pre-owned`, `Rental`), point to a passing Velcro shirt, a rental shirt showing deposit separately, and scroll to **Excluded options** (magnetic shirt blocked because implanted device is unknown, slim shirt tight, designer kurta over budget). Click **Simulate Rent (Demo)** on a rental card.
  - Narration: *"VEYRA fetches 20 sample listings and runs deterministic size, dressing, and budget rules on every item. Blocked, tight, and over-budget items are separated with clear reasons. Demo-only buy, rent, and reserve buttons let you test the flow with no payments or accounts."*
- **1:25 – 2:05 | Compare & Tailor Card (`/compare`)**
  - Visual: Select 2–3 options on `/discover` and click **Compare Selected**, arriving on `/compare`. Show the Reference column alongside selected options, open **View Tailor Card** on the pre-owned button shirt, and click **Copy Tailor Card**.
  - Narration: *"On Compare, you see up to three options side by side. For a button shirt that needs a fastening change, VEYRA generates a Tailor Card with sample INR costs — automatically avoiding magnets because implanted device is unknown — and lets you copy or download instructions for a tailor."*
- **2:05 – 2:45 | Optional Try-On & Honest Guardrails (`/try-on`)**
  - Visual: Click **Run Try-On (Optional)** or open `/try-on`, show the consenting-adult checkbox, `MOCK_TRYON` banner, and generated preview labelled *"AI-generated appearance preview, not a fit check"*.
  - Narration: *"Virtual try-on runs strictly on the backend via Clothsy AI — or in clearly labelled MOCK_TRYON mode with zero credits — only when you click, after confirming adult consent, with caching and daily caps. Every preview is clearly labelled as an appearance preview, not a fit check, while VEYRA's deterministic rules handle real fit, dressing access, and safety."*
