/**
 * Shared frontend API endpoint constants and JSDoc contract definitions.
 *
 * Task T4 defines these contracts so both developers can integrate
 * independently without mismatching endpoint paths or payload shapes.
 *
 * Implemented endpoints (live in backend):
 *   - GET /api/health
 *   - GET /api/health/db
 *
 * Planned endpoints (T5+ — do NOT assume live responses yet).
 */

export const API_ENDPOINTS = {
  // Implemented (T1–T3)
  health: "/api/health",
  healthDb: "/api/health/db",

  // Planned — Marketplace & Catalogue (Developer B)
  garments: "/api/garments",
  garmentById: (id) => `/api/garments/${encodeURIComponent(id)}`,
  garmentListings: (id) => `/api/garments/${encodeURIComponent(id)}/listings`,
  listings: "/api/listings",

  // Planned — User Profiles & Wardrobe (Developer A)
  profiles: "/api/profiles",
  profileById: (id) => `/api/profiles/${encodeURIComponent(id)}`,
  wardrobe: "/api/wardrobe",
  wardrobeById: (id) => `/api/wardrobe/${encodeURIComponent(id)}`,

  // Implemented — AI Intelligence & Evaluation (Developer A)
  analyzeGarment: "/api/analysis/garment",
  evaluate: "/api/evaluate",
  rankRecommendations: "/api/recommendations/rank",
  recommendations: "/api/recommendations",
  tryOnJobs: "/api/try-on",
  tryOnJobById: (jobId) => `/api/try-on/${encodeURIComponent(jobId)}`,

  // Planned — Adaptation & Tailor Cards (Developer B)
  tailorCards: "/api/tailor-cards",
  tailorCardById: (cardId) => `/api/tailor-cards/${encodeURIComponent(cardId)}`,
};

/**
 * Shared standard error envelope returned by the FastAPI backend.
 * @typedef {Object} ApiErrorResponse
 * @property {{ code: string, message: string, details?: unknown }} error
 */

/**
 * Garment channel types for marketplace listings.
 * @typedef {"retail" | "resale" | "rental"} ChannelType
 */

/**
 * Recommendation channels (includes adaptation pathway).
 * @typedef {"retail" | "resale" | "rental" | "adaptation"} RecommendationChannel
 */

/**
 * Virtual try-on job status lifecycle.
 * @typedef {"pending" | "processing" | "completed" | "failed" | "cancelled"} TryOnStatus
 */

/**
 * Additive enums & typedefs (Task J1).
 */
export const IMPLANTED_DEVICE_STATUS = ["yes", "no", "unknown"];
export const LISTING_ROUTES = ["own", "preowned", "rental", "new"];
export const SIZE_FIT_STATUS = ["fits", "tight", "loose", "unknown"];
export const DRESSING_STATUS = ["easy", "needs_change", "blocked", "unknown"];
export const BUDGET_STATUS = ["within", "over", "unknown"];

/**
 * Browser-only dressing profile sent with requests via `inline_profile`.
 * Do NOT store sensitive fields like `implanted_device` in SQLite.
 * @typedef {Object} DressingProfile
 * @property {{ chest_cm?: number|null, waist_cm?: number|null, shoulder_cm?: number|null }} [measurements_cm]
 * @property {boolean|null} [one_handed_dressing]
 * @property {boolean|null} [limited_grip]
 * @property {boolean|null} [limited_overhead_reach]
 * @property {"yes"|"no"|"unknown"} [implanted_device]
 * @property {string|number|null} [budget_min_inr]
 * @property {string|number|null} [budget_max_inr]
 * @property {string|number|null} [rental_budget_max_inr]
 */

/**
 * Garment listing shape (channel + additive Task J1 fields).
 * @typedef {Object} GarmentListing
 * @property {string} [id]
 * @property {string} [garment_id]
 * @property {ChannelType} channel
 * @property {"own"|"preowned"|"rental"|"new"|null} [route]
 * @property {string|number|null} [purchase_price_inr]
 * @property {string|number|null} [rental_price_inr]
 * @property {number|null} [rental_duration_days]
 * @property {string|number|null} [security_deposit_inr]
 * @property {boolean|null} [alterations_allowed]
 * @property {boolean} [is_sample]
 */

/**
 * Evaluation outcome fields on a recommendation item (Task J1).
 * @typedef {Object} GarmentEvaluation
 * @property {"fits"|"tight"|"loose"|"unknown"|null} [size_status]
 * @property {"easy"|"needs_change"|"blocked"|"unknown"|null} [dressing_status]
 * @property {"within"|"over"|"unknown"|null} [budget_status]
 * @property {string[]} [reasons]
 */

/**
 * Virtual try-on result payload (Task J1 additive cache/path fields).
 * @typedef {Object} TryOnResult
 * @property {string} job_id
 * @property {TryOnStatus} status
 * @property {string|null} [generated_image_ref]
 * @property {string|null} [saved_result_path]
 * @property {string|null} [cache_key]
 * @property {{ code: string, message: string, retryable?: boolean }|null} [error]
 */

/**
 * Shared service ownership reference for parallel development:
 * - Developer A (AI & Personal): profiles, wardrobe, garment analysis, recommendations, try-on
 * - Developer B (Marketplace & Adaptation): garments, listings, retail/resale/rental, tailor cards
 */
export const ESTIMATED_FIT_DISCLAIMER =
  "Compatibility scores and fit notes are AI/rule-based estimates based on available data and are not a guarantee of physical fit or comfort.";
