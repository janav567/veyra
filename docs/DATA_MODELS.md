# VEYRA — Shared Data Models

This document defines the shared SQLAlchemy database models, units, conventions, enums, and relationships established in **Task T4**.

Source of truth:
- Enums: `backend/app/models/enums.py`
- ORM Models: `backend/app/models/garment.py`, `profile.py`, `wardrobe.py`
- Validation Schemas: `backend/app/schemas/`

## Core Conventions

| Convention | Standard |
| --- | --- |
| Primary Keys | UUIDv4 strings (`String(36)`) |
| Timestamps | UTC `DateTime(timezone=True)` (`created_at`, `updated_at`) |
| Lengths / Measurements | Centimetres (`cm`), suffix `_cm`, validated `0 < value <= 300` |
| Currency / Prices | Indian Rupees (`INR`), suffix `_inr`, `Numeric(10, 2)`, validated `>= 0` |
| Naming | `snake_case` in backend DB & JSON payloads |
| Unknown vs Negative | `null` (`None`) = **unknown / not provided / not assessed**; `false` = **confirmed no**; `[]` = **confirmed none** |
| Privacy | Dressing profile (incl. `implanted_device`) is kept in the browser and sent per request via `inline_profile`. **Flag:** existing `user_profiles` table in SQLite predates this rule and is NOT expanded with the new dressing/safety fields. |
| Fit Honesty | Compatibility scores are **estimates** (`is_estimate: true`) — never guaranteed physical fit |

## Entity Relationship Overview

```mermaid
erDiagram
    GARMENT ||--o{ GARMENT_LISTING : "has channel options"
    USER_PROFILE ||--o{ WARDROBE_ITEM : "owns"
    GARMENT |o--o{ WARDROBE_ITEM : "optional catalogue link"

    GARMENT {
        string id PK
        string name
        string category
        string brand "nullable"
        json images "nullable"
        json available_sizes "nullable"
        json measurements_cm "nullable"
        string stretch "nullable"
        string fit_type "nullable"
        string closure_type "nullable"
        string closure_position "nullable"
        json accessibility_features "nullable"
        boolean is_adaptive "nullable (null=unknown)"
    }

    GARMENT_LISTING {
        string id PK
        string garment_id FK
        string channel "retail|resale|rental"
        decimal purchase_price_inr "nullable"
        decimal rental_price_inr "nullable"
        int rental_duration_days "nullable"
        string condition "nullable"
        string size_label "nullable"
        string availability_status
    }

    USER_PROFILE {
        string id PK
        string display_name "nullable"
        json measurements_cm "nullable"
        string preferred_fit "nullable"
        decimal budget_min_inr "nullable"
        decimal budget_max_inr "nullable"
        decimal rental_budget_max_inr "nullable"
        json accessibility_preferences "nullable"
        boolean requires_dressing_assistance "nullable"
    }

    WARDROBE_ITEM {
        string id PK
        string profile_id FK
        string source_garment_id FK "nullable"
        string name
        json measurements_cm "nullable"
        boolean open_to_alteration "nullable"
        json alteration_preferences "nullable"
    }
```

## Tables

### 1. `garments`
Canonical garment record shared across retail, resale, rental, and AI modules.

- **Identity & metadata:** `id`, `name` (required), `description`, `category` (`GarmentCategory`, required), `brand`
- **Visual & style:** `images` (`list[str] | null`), `colour`, `material`, `style`, `occasion`
- **Sizing & measurements:** `available_sizes` (`list[str] | null`), `measurements_cm` (JSON dict keyed by size label, e.g. `{"M": {"chest_cm": 102, "garment_length_cm": 70}}`)
- **Construction & dressability:** `stretch` (`StretchLevel`), `fit_type` (`FitType`), `closure_type` (`ClosureType`), `closure_position` (`ClosurePosition`), `opening_type` (`OpeningType`, additive J1), `neckline_type` (`NecklineType`, additive J1)
- **Confidence & confirmation (additive J1):** `field_confidence` (`dict[str, float] | null`, each score in `[0.0, 1.0]`), `user_confirmed` (`bool | null`)
- **Accessibility flags (nullable = unknown, `false` = confirmed absent):** `accessibility_features` (`list[AccessibilityFeature] | null`), `is_adaptive`, `has_tag_free_finish`, `is_seated_fit_friendly`
- **Relationship:** `listings` → `garment_listings` (`cascade="all, delete-orphan"`)

### 2. `garment_listings`
Separate channel-specific purchase or rental records so one garment can have multiple retail, resale, and rental options across sellers, sizes, and conditions.

- **Foreign key:** `garment_id` → `garments.id` (`ON DELETE CASCADE`)
- **Channel & seller:** `channel` (`retail` | `resale` | `rental`), `route` (`ListingRoute`: `own` | `preowned` | `rental` | `new`, additive J1 — maps `retail↔new`, `resale↔preowned`, `rental↔rental`, owned/wardrobe↔`own`), `seller_name`, `listing_url`, `size_label`, `condition` (`GarmentCondition`), `availability_status` (`AvailabilityStatus`), `stock_quantity`
- **Alterations & sample flag (additive J1):** `alterations_allowed` (`bool | null`), `is_sample` (`bool`, default `false`)
- **Pricing (`INR`):** `purchase_price_inr`, `rental_price_inr`, `rental_duration_days` (`>= 1`, rental only), `security_deposit_inr` (rental only)
- **Constraints:** non-negative prices/deposit/stock; rental listings cannot supply `purchase_price_inr` without `rental_price_inr`; non-rental listings cannot supply `rental_duration_days` or `security_deposit_inr`.

### 3. `user_profiles` *(FLAGGED — Browser-Only Dressing Profile Policy)*
> **Task J1 Flag:** This table currently stores dressing preferences (`measurements_cm`, `preferred_closures`, `avoided_closures`, `accessibility_preferences`, `requires_dressing_assistance`, `dressing_assistance_notes`) in SQLite and is referenced by `wardrobe_items.profile_id`. Per Task J1 policy, **the dressing profile stays in the browser and is sent with requests via `RecommendationRequest.inline_profile`**. The new Task J1 fields (`one_handed_dressing`, `limited_grip`, `limited_overhead_reach`, `implanted_device`) exist **only on the Pydantic request schema** (`UserProfileBase`) and are **not** stored in `user_profiles`.

Optional, privacy-respecting preference profile.

- **Identity:** `id`, `display_name` (optional; no authentication yet)
- **Measurements:** `measurements_cm` (`BodyMeasurementsCm` — `height_cm`, `chest_cm`, `bust_cm`, `waist_cm`, `hip_cm`, `shoulder_cm`, `sleeve_length_cm`, `torso_length_cm`, `inseam_cm`, `neck_cm`, `armhole_cm`, `wrist_cm`, `thigh_cm`)
- **Style & fit:** `preferred_fit`, `preferred_styles`, `preferred_colours`
- **Budget (`INR`):** `budget_min_inr`, `budget_max_inr` (validated `min <= max`), `rental_budget_max_inr`, `preferred_channels`
- **Dressing accessibility (practical preferences only):** `preferred_closures`, `avoided_closures`, `accessibility_preferences`, `requires_dressing_assistance` (`null` = prefer not to say / unknown), `dressing_assistance_notes`
- **Browser-only Task J1 fields (Pydantic `UserProfileBase` only — NOT DB columns):** `one_handed_dressing` (`bool | null`), `limited_grip` (`bool | null`), `limited_overhead_reach` (`bool | null`), `implanted_device` (`yes` | `no` | `unknown`, default `unknown` — used purely to prevent unsafe closure suggestions such as magnets)
- **Relationship:** `wardrobe_items` → `wardrobe_items` (`cascade="all, delete-orphan"`)

### 4. `wardrobe_items`
Garments already owned by the user for styling, matching, or adaptation planning.

- **Foreign keys:** `profile_id` → `user_profiles.id` (`ON DELETE CASCADE`), `source_garment_id` → `garments.id` (`ON DELETE SET NULL`, optional)
- **Garment attributes:** `name`, `description`, `category`, `brand`, `images`, `colour`, `material`, `style`, `occasion`, `size_label`, `measurements_cm`, `stretch`, `fit_type`, `closure_type`, `closure_position`, `accessibility_features`, `condition`
- **Alteration preferences:** `open_to_alteration` (`null` / `true` / `false`), `alteration_preferences` (`list[str] | null`), `alteration_notes`

### 5. `schema_versions`
Lightweight revision tracking table managed by `backend/app/database/init_db.py`.

- Current revision: `2026_12_t4_shared_schemas`

## Non-Persisted API Contracts (Pydantic Schemas)

| Contract | Schema File | Purpose |
| --- | --- | --- |
| Recommendation | `backend/app/schemas/recommendation.py` | Reference analysis, compatibility scores across size/accessibility/budget/style, alterations, uncertainty, fit disclaimer |
| Virtual Try-On | `backend/app/schemas/try_on.py` | Provider-agnostic request/status/result/error contract enforcing adult & consent confirmation |
| Tailor Card | `backend/app/schemas/tailor_card.py` | Garment ref, difficulties, modifications, relevant cm measurements, INR cost range, professional review instructions |

## Key Enums (`backend/app/models/enums.py`)

- `GarmentCategory`: `top`, `shirt`, `dress`, `trousers`, `skirt`, `jacket`, `blazer`, `coat`, `outerwear`, `knitwear`, `ethnic_wear`, `co_ord`, `jumpsuit`, `other`
- `ChannelType`: `retail`, `resale`, `rental`
- `RecommendationChannel`: `retail`, `resale`, `rental`, `adaptation`
- `GarmentCondition`: `new_with_tags`, `new_without_tags`, `like_new`, `gently_used`, `good`, `fair`
- `FitType`: `slim`, `tailored`, `regular`, `relaxed`, `oversized`, `adjustable`
- `StretchLevel`: `none`, `low`, `medium`, `high`
- `ClosureType`: `none_pull_on`, `buttons`, `zipper`, `magnetic`, `velcro`, `snaps`, `tie_wrap`, `hooks`, `mixed`, `other`
- `ClosurePosition`: `front`, `side`, `back`, `shoulder`, `waist`, `full_opening`, `none`, `other`
- `AccessibilityFeature`: `magnetic_closure`, `front_opening`, `side_opening`, `wide_opening`, `easy_grip_pull`, `pull_on_no_fastening`, `elastic_waist`, `adjustable_straps`, `tag_free`, `flat_seams`, `soft_lining`, `seated_fit_friendly`, `adaptive_back_rise`, `sensory_friendly`, `one_handed_dressing`, `generous_armhole`
- `AvailabilityStatus`: `available`, `reserved`, `unavailable`, `sold`
- `CompatibilityLevel`: `strong_match`, `partial_match`, `needs_adaptation`, `unlikely_match`, `insufficient_data`
- `UncertaintyLevel`: `low`, `medium`, `high`
- `TryOnStatus`: `pending`, `processing`, `completed`, `failed`, `cancelled`
- `ModificationDifficulty`: `simple`, `moderate`, `complex`, `professional_only`
- **Additive enums (Task J1):**
  - `ImplantedDeviceStatus`: `yes`, `no`, `unknown`
  - `ListingRoute`: `own`, `preowned`, `rental`, `new`
  - `OpeningType`: `full_front`, `partial_front`, `full_back`, `partial_back`, `side`, `wrap`, `pullover`, `none`, `other`
  - `NecklineType`: `crew`, `v_neck`, `scoop`, `boat`, `collar`, `mock_neck`, `turtleneck`, `square`, `wrap`, `off_shoulder`, `other`
  - `SizeFitStatus`: `fits`, `tight`, `loose`, `unknown`
  - `DressingStatus`: `easy`, `needs_change`, `blocked`, `unknown`
  - `BudgetStatus`: `within`, `over`, `unknown`

> **Dev SQLite note:** Because `Base.metadata.create_all()` does not add new columns to pre-existing tables, existing local `backend/data/veyra.db` files created during T4 should be deleted and recreated on startup (or migrated via Alembic later) when persistence routes start using the new `garments` / `garment_listings` columns.

## Safe Schema Initialisation & Migration Strategy

1. `init_db()` runs automatically via FastAPI lifespan startup.
2. Uses idempotent `Base.metadata.create_all()` — creates missing tables without dropping or overwriting existing data.
3. Records applied revisions in `schema_versions` (`2026_12_t4_shared_schemas`).
4. SQLite foreign key enforcement (`PRAGMA foreign_keys=ON`) is enabled on every connection.
5. **Upgrade path:** When breaking column changes are required in post-hackathon milestones, introduce Alembic migrations rather than destructive drops.
