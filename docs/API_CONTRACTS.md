# VEYRA — Shared API Contracts

This document defines the API contracts shared between the **frontend** and **backend** teams as of **Task T4**.

- All base URLs default to `http://localhost:8000` in local development (`VITE_API_BASE_URL`).
- All lengths/measurements use **centimetres (`cm`)**.
- All prices/budgets use **Indian Rupees (`INR`)**.
- Unknown values are represented as `null` (distinct from confirmed `false` or `[]`).
- Shared frontend endpoint constants live in `frontend/src/services/contracts.js`.

## Standard Error Format (All Endpoints)

```json
{
  "error": {
    "code": "validation_error",
    "message": "Request validation failed.",
    "details": []
  }
}
```

| HTTP Status | Typical Code | When Returned |
| --- | --- | --- |
| `400` | `app_error` | Predictable domain error |
| `404` | `http_404` | Resource or route not found |
| `422` | `validation_error` | Pydantic request validation failure |
| `500` | `internal_server_error` | Unexpected unhandled error (details logged server-side only) |
| `503` | `database_unavailable` / `database_error` | Database connectivity or SQLAlchemy error |

---

## Implemented Endpoints (Live Today)

### `GET /api/health`
Service liveness check used by the frontend `/status` page.

**Response `200 OK`:**
```json
{
  "status": "ok",
  "service": "VEYRA API",
  "version": "0.1.0",
  "environment": "development"
}
```

### `GET /api/health/db`
SQLite connectivity check.

**Response `200 OK`:**
```json
{
  "status": "ok",
  "database": "connected",
  "dialect": "sqlite"
}
```

**Response `503 Service Unavailable`:** Standard error envelope with `code: "database_unavailable"`.

### Additional Live Endpoints (Tasks J2–J5, N1–N5, F1)
- `POST /api/analysis/garment` — Analyze a JPEG/PNG garment photo (max 4 MB, JSON base64) via Gemini with `manual_fallback` when `GEMINI_API_KEY` is missing or fails (`GarmentAnalysisRequest` → `GarmentAnalysisResponse`).
- `POST /api/evaluate` — Deterministic upper-body evaluation (`EvaluationRequest` → `EvaluationResponse`) using inline browser profile, garment, and listing.
- `GET /api/listings` — List seeded/available listings with optional `route`, `category`, and `max_price_inr` filters (`ListingWithGarmentRead[]`).
- `GET /api/listings/{listing_id}` — Fetch a single listing with nested garment and image references.
- `GET /api/sample-images/{filename}` — Serve committed garment images/placeholders from `sample-images/`.
- `POST /api/recommendations/rank` — Filter (`blocked`, `tight`, `over`), flag unknowns, and rank candidates by style similarity (`category`, `colour`, `neckline_type`) then total INR cost (`RankingRequest` → `RankingResponse`).
- `GET /api/try-on/config`, `POST /api/try-on`, `GET /api/try-on/{job_id}`, `GET /api/try-on/{job_id}/result` — Backend-only Clothsy AI integration with `MOCK_TRYON`, SHA-256 caching, and daily/per-visitor caps.

---

## Planned Endpoints (Contracts Defined — Not Yet Implemented)

> The routes below are **planned for Task T5+**. Their Pydantic contracts already exist under `backend/app/schemas/` so both developers can work in parallel immediately.

### Module Ownership (Two-Developer Split)

| Developer | Backend Modules | Frontend Modules | Planned Endpoints |
| --- | --- | --- | --- |
| **Developer A** (AI & Personal) | `features/profiles`, `features/wardrobe`, `features/analysis`, `features/recommendations`, `features/try_on` | `features/profile`, `features/wardrobe`, `features/discovery`, `features/try-on` | `/api/profiles*`, `/api/wardrobe*`, `/api/analysis/*`, `/api/recommendations`, `/api/try-on*` |
| **Developer B** (Marketplace & Adaptation) | `features/garments`, `features/marketplace`, `features/adaptation` | `features/marketplace`, `features/adaptation` | `/api/garments*`, `/api/listings*`, `/api/tailor-cards*` |

---

### 1. Garments & Listings *(Planned — Developer B)*

- `GET /api/garments` — List/filter garments (returns `GarmentWithListingsRead[]`)
- `POST /api/garments` — Create garment with optional initial listings (`GarmentCreate` → `GarmentWithListingsRead`)
- `GET /api/garments/{id}` — Fetch single garment and its channel listings
- `POST /api/garments/{id}/listings` — Add retail, resale, or rental listing (`GarmentListingCreate` → `GarmentListingRead`)
- `GET /api/listings` — Query listings across `retail`, `resale`, `rental` (additive `route`: `own` | `preowned` | `rental` | `new`)

**Example `GarmentListingRead` payload (Task J1 — standalone listing example):**
```json
{
  "id": "list-rent-001",
  "garment_id": "garm-linen-shirt-01",
  "channel": "rental",
  "route": "rental",
  "seller_name": "Rent Loop Example",
  "listing_url": null,
  "currency": "INR",
  "purchase_price_inr": null,
  "rental_price_inr": "650.00",
  "rental_duration_days": 4,
  "security_deposit_inr": "500.00",
  "condition": "like_new",
  "size_label": "M",
  "availability_status": "available",
  "stock_quantity": 1,
  "alterations_allowed": false,
  "is_sample": true,
  "notes": "Sample rental listing. Permanent alterations are not permitted.",
  "created_at": "2026-12-24T03:30:00Z",
  "updated_at": "2026-12-24T03:30:00Z"
}
```

**Example `GarmentCreate` payload:**
```json
{
  "name": "Relaxed Linen Front-Open Shirt",
  "description": "Breathable woven shirt with concealed magnetic front placket.",
  "category": "shirt",
  "brand": null,
  "images": ["/placeholders/linen-shirt-01.png"],
  "colour": "ivory",
  "material": "100% linen",
  "style": "minimal",
  "occasion": "everyday",
  "available_sizes": ["M", "L", "XL"],
  "measurements_cm": {
    "M": {
      "chest_cm": 106.0,
      "shoulder_cm": 45.0,
      "sleeve_length_cm": 59.0,
      "garment_length_cm": 72.0
    }
  },
  "stretch": "none",
  "fit_type": "relaxed",
  "closure_type": "magnetic",
  "closure_position": "front",
  "opening_type": "full_front",
  "neckline_type": "collar",
  "field_confidence": {
    "closure_type": 0.96,
    "opening_type": 0.92,
    "neckline_type": 0.89,
    "stretch": 0.74
  },
  "user_confirmed": true,
  "accessibility_features": ["magnetic_closure", "front_opening", "one_handed_dressing"],
  "is_adaptive": true,
  "has_tag_free_finish": null,
  "is_seated_fit_friendly": null,
  "listings": [
    {
      "channel": "retail",
      "seller_name": "Studio Example",
      "currency": "INR",
      "purchase_price_inr": "2899.00",
      "condition": "new_with_tags",
      "size_label": "M",
      "availability_status": "available",
      "stock_quantity": 5
    },
    {
      "channel": "rental",
      "seller_name": "Rent Loop Example",
      "currency": "INR",
      "rental_price_inr": "650.00",
      "rental_duration_days": 4,
      "security_deposit_inr": "500.00",
      "condition": "like_new",
      "size_label": "M",
      "availability_status": "available"
    }
  ]
}
```

---

### 2. User Profiles *(Planned — Developer A; Dressing Profile Kept in Browser)*

> **Task J1 Privacy Rule:** Keep the dressing profile in the browser and send it with requests via `RecommendationRequest.inline_profile`. The existing `user_profiles` SQLite table is flagged in `docs/DATA_MODELS.md` and does **not** store `one_handed_dressing`, `limited_grip`, `limited_overhead_reach`, or `implanted_device`.

- `POST /api/profiles` — Create profile (`UserProfileCreate` → `UserProfileRead`)
- `GET /api/profiles/{id}` — Fetch profile (`UserProfileRead`)
- `PATCH /api/profiles/{id}` — Update preferences (`UserProfileUpdate` → `UserProfileRead`)

**Example `UserProfileCreate` payload (all fields optional, no medical fields):**
```json
{
  "display_name": "Asha",
  "measurements_cm": {
    "chest_cm": 96.0,
    "waist_cm": 82.0,
    "hip_cm": 104.0
  },
  "preferred_fit": "relaxed",
  "preferred_styles": ["minimal", "editorial"],
  "preferred_colours": ["forest green", "ivory"],
  "currency": "INR",
  "budget_min_inr": "1000.00",
  "budget_max_inr": "4000.00",
  "rental_budget_max_inr": "900.00",
  "preferred_channels": ["resale", "rental", "retail"],
  "preferred_closures": ["magnetic", "tie_wrap"],
  "avoided_closures": ["hooks"],
  "accessibility_preferences": ["front_opening", "tag_free"],
  "requires_dressing_assistance": null,
  "dressing_assistance_notes": null,
  "one_handed_dressing": true,
  "limited_grip": true,
  "limited_overhead_reach": false,
  "implanted_device": "unknown"
}
```

---

### 3. Wardrobe *(Planned — Developer A)*

- `GET /api/wardrobe?profile_id={id}` — List owned garments (`WardrobeItemRead[]`)
- `POST /api/wardrobe` — Add owned garment (`WardrobeItemCreate` → `WardrobeItemRead`)
- `PATCH /api/wardrobe/{id}` — Update measurements or alteration preferences
- `DELETE /api/wardrobe/{id}` — Remove garment from wardrobe

---

### 4. Garment Analysis & Recommendations *(Planned — Developer A)*

- `POST /api/analysis/garment` — Analyze reference image (returns `ReferenceGarmentAnalysis`)
- `POST /api/recommendations` — Generate cross-channel recommendations (`RecommendationRequest` → `RecommendationResponse`)

**Example `RecommendationRequest`:**
```json
{
  "profile_id": "prof-123",
  "reference_garment_id": "garm-456",
  "channels": ["retail", "resale", "rental", "adaptation"],
  "max_budget_inr": "3500.00",
  "include_adaptations": true,
  "limit": 10
}
```

**Example `GarmentRecommendationItem` Evaluation Payload (Task J1):**
```json
{
  "garment_id": "garm-linen-shirt-01",
  "listing_id": "list-preowned-002",
  "wardrobe_item_id": null,
  "channel": "resale",
  "title": "Pre-owned Button-Front Cotton Shirt (L)",
  "recommended_size": "L",
  "price_inr": "1299.00",
  "currency": "INR",
  "is_closest_yes": true,
  "closest_yes_summary": "Fits chest and shoulder with room to layer and stays under INR 2,000; swapping buttons for easy-grip snaps makes dressing one-handed friendly.",
  "size_status": "fits",
  "dressing_status": "needs_change",
  "budget_status": "within",
  "reasons": [
    "Estimated garment chest (106 cm) gives ~10 cm ease over 96 cm body chest.",
    "Small front buttons conflict with limited_grip=true and one_handed_dressing=true.",
    "Listing price (INR 1,299) plus estimated alteration (INR 450) stays within INR 2,500 budget.",
    "implanted_device is unknown, so magnetic closures are NOT recommended until confirmed 'no'."
  ],
  "size_compatibility": {
    "score": 88.0,
    "level": "strong_match",
    "is_estimate": true,
    "explanation": "Estimated garment chest (106 cm) and shoulder (45 cm) align well with relaxed fit preference.",
    "positive_factors": ["Chest ease within relaxed fit range"],
    "challenges": [],
    "missing_information": ["sleeve_length_cm"],
    "uncertainty": "medium"
  },
  "accessibility_compatibility": {
    "score": 52.0,
    "level": "needs_adaptation",
    "is_estimate": true,
    "explanation": "Full-front opening helps, but small buttons require fine grip; magnets avoided because implanted_device is unknown.",
    "positive_factors": ["Full-front opening avoids overhead dressing"],
    "challenges": ["Small front buttons"],
    "missing_information": ["implanted_device"],
    "uncertainty": "medium"
  },
  "budget_compatibility": {
    "score": 92.0,
    "level": "strong_match",
    "is_estimate": true,
    "explanation": "INR 1,299 listing + ~INR 450 alteration is within INR 2,500 budget.",
    "positive_factors": ["Within budget including estimated alteration"],
    "challenges": [],
    "missing_information": [],
    "uncertainty": "low"
  },
  "style_compatibility": {
    "score": 85.0,
    "level": "strong_match",
    "is_estimate": true,
    "explanation": "Matches reference collared minimal silhouette and neutral palette.",
    "positive_factors": ["Matching collar neckline and minimal silhouette"],
    "challenges": [],
    "missing_information": [],
    "uncertainty": "low"
  },
  "overall_compatibility": {
    "score": 79.0,
    "level": "needs_adaptation",
    "is_estimate": true,
    "explanation": "Strong pre-owned match that becomes easy to dress with a simple fastening change.",
    "positive_factors": ["Fits measurements", "Within budget", "Full-front opening"],
    "challenges": ["Button fastening needs adaptation"],
    "missing_information": ["sleeve_length_cm", "implanted_device"],
    "uncertainty": "medium"
  },
  "suggested_alterations": [
    {
      "title": "Replace buttons with larger easy-grip snaps or Velcro",
      "description": "Avoid magnetic snaps until implanted_device is confirmed 'no'. Keep outer buttons decorative for original look.",
      "difficulty": "moderate",
      "estimated_cost_inr": "450.00",
      "relevant_measurements_cm": { "placket_length_cm": 58.0 },
      "requires_tailor_review": true
    }
  ],
  "missing_information": ["sleeve_length_cm", "implanted_device"],
  "uncertainty": "medium",
  "disclaimer": "Compatibility scores and fit notes are AI/rule-based estimates based on available data and are not a guarantee of physical fit or comfort."
}
```

**Example `RecommendationResponse` (abbreviated):**
```json
{
  "request_id": "req-001",
  "reference_analysis": {
    "source_garment_id": "garm-456",
    "category": "shirt",
    "closure_type": "buttons",
    "closure_position": "front",
    "missing_information": ["stretch", "sleeve_length_cm"],
    "uncertainty": "medium"
  },
  "recommendations": [
    {
      "garment_id": "garm-789",
      "listing_id": "list-101",
      "channel": "adaptation",
      "title": "Button-front cotton shirt with magnetic placket conversion",
      "recommended_size": "M",
      "price_inr": "1499.00",
      "currency": "INR",
      "is_closest_yes": true,
      "closest_yes_summary": "Style and budget align; replacing front buttons with magnetic snaps addresses closure preferences.",
      "size_compatibility": {
        "score": 82.0,
        "level": "strong_match",
        "is_estimate": true,
        "explanation": "Estimated garment chest (104 cm) allows ~8 cm ease over 96 cm body chest.",
        "positive_factors": ["Chest ease within relaxed fit range"],
        "challenges": [],
        "missing_information": ["sleeve_length_cm"],
        "uncertainty": "medium"
      },
      "accessibility_compatibility": {
        "score": 55.0,
        "level": "needs_adaptation",
        "is_estimate": true,
        "explanation": "Standard buttons do not match magnetic closure preference without alteration.",
        "positive_factors": ["Front opening available"],
        "challenges": ["Requires button fastening"],
        "missing_information": ["tag_free_finish"],
        "uncertainty": "medium"
      },
      "budget_compatibility": {
        "score": 90.0,
        "level": "strong_match",
        "is_estimate": true,
        "explanation": "Listing price is within budget; verify alteration cost separately.",
        "positive_factors": ["Within INR 3,500 budget"],
        "challenges": [],
        "missing_information": [],
        "uncertainty": "low"
      },
      "style_compatibility": {
        "score": 88.0,
        "level": "strong_match",
        "is_estimate": true,
        "explanation": "Relaxed minimal silhouette matches reference cues.",
        "positive_factors": ["Matching colour family and silhouette"],
        "challenges": [],
        "missing_information": [],
        "uncertainty": "low"
      },
      "overall_compatibility": {
        "score": 78.0,
        "level": "needs_adaptation",
        "is_estimate": true,
        "explanation": "Strong fit and budget candidate with one reversible fastening modification.",
        "positive_factors": ["Good chest ease", "Within budget"],
        "challenges": ["Front buttons need adaptation"],
        "missing_information": ["sleeve_length_cm"],
        "uncertainty": "medium"
      },
      "suggested_alterations": [
        {
          "title": "Convert front buttons to magnetic snaps",
          "description": "Sew concealed magnetic closures behind the existing placket while keeping decorative outer buttons.",
          "difficulty": "moderate",
          "estimated_cost_inr": "450.00",
          "relevant_measurements_cm": { "placket_length_cm": 58.0 },
          "requires_tailor_review": true
        }
      ],
      "missing_information": ["sleeve_length_cm", "tag_free_finish"],
      "uncertainty": "medium",
      "disclaimer": "Compatibility scores and fit notes are AI/rule-based estimates based on available data and are not a guarantee of physical fit or comfort."
    }
  ],
  "missing_information": ["sleeve_length_cm"],
  "uncertainty": "medium",
  "fit_disclaimer": "Compatibility scores and fit notes are AI/rule-based estimates based on available data and are not a guarantee of physical fit or comfort."
}
```

---

### 5. Virtual Try-On *(Planned — Developer A, provider-agnostic)*

> Does not assume Clothsy AI's external API format. Keys remain strictly server-side.

- `POST /api/try-on` — Submit try-on job (`TryOnRequest` → `TryOnResponse`)
- `GET /api/try-on/{job_id}` — Poll job status & generated image reference (`TryOnResponse`)

**Example `TryOnRequest`:**
```json
{
  "person_image_ref": "uploads/person-001.jpg",
  "garment_image_ref": "catalogue/linen-shirt-01.jpg",
  "garment_id": "garm-789",
  "consent_confirmed": true,
  "adult_confirmation": true
}
```

**Example `TryOnResponse`:**
```json
{
  "job_id": "tryon-001",
  "status": "completed",
  "person_image_ref": "uploads/person-001.jpg",
  "garment_image_ref": "catalogue/linen-shirt-01.jpg",
  "garment_id": "garm-789",
  "generated_image_ref": "results/tryon-001.png",
  "saved_result_path": "backend/data/try_on/tryon-001.png",
  "cache_key": "sha256:person001_garm789_v1",
  "provider_status_note": null,
  "error": null,
  "created_at": "2026-12-23T18:00:00Z",
  "updated_at": "2026-12-23T18:00:12Z"
}
```

---

### 6. Tailor Card *(Planned — Developer B)*

- `POST /api/tailor-cards` — Generate/save a tailor instruction card (`TailorCardCreateRequest` → `TailorCardRead`)
- `GET /api/tailor-cards/{card_id}` — Fetch tailor card (`TailorCardRead`)

**Example `TailorCardCreateRequest`:**
```json
{
  "original_garment": {
    "wardrobe_item_id": "ward-001",
    "name": "Cotton Poplin Shirt",
    "size_label": "L"
  },
  "profile_id": "prof-123",
  "identified_difficulties": ["Small buttons are difficult to fasten"],
  "suggested_modifications": [
    {
      "title": "Hidden magnetic placket",
      "instruction": "Replace functional buttons with sewn-in magnetic discs; reattach original buttons decoratively.",
      "difficulty": "moderate",
      "relevant_measurements_cm": { "placket_length_cm": 60.0 },
      "estimated_cost_min_inr": "350.00",
      "estimated_cost_max_inr": "600.00"
    }
  ],
  "relevant_measurements_cm": { "chest_cm": 96.0, "placket_length_cm": 60.0 },
  "estimated_total_cost_min_inr": "350.00",
  "estimated_total_cost_max_inr": "600.00",
  "currency": "INR",
  "tailor_review_instructions": "Confirm fabric weight and magnet placement with the wearer before stitching.",
  "missing_information": ["placket_width_cm"],
  "uncertainty": "medium"
}
```

---

## Shared Frontend Service Interfaces

Defined in `frontend/src/services/contracts.js`:
- `API_ENDPOINTS`: canonical URL paths for implemented and planned endpoints.
- `ESTIMATED_FIT_DISCLAIMER`: shared user-facing disclaimer string.
- JSDoc typedefs: `ApiErrorResponse`, `ChannelType`, `RecommendationChannel`, `TryOnStatus`.
- Existing live client: `frontend/src/services/api.js` (`fetchHealth()`).
