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

  // Planned — AI Intelligence & Try-On (Developer A)
  analyzeGarment: "/api/analysis/garment",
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
 * Shared service ownership reference for parallel development:
 * - Developer A (AI & Personal): profiles, wardrobe, garment analysis, recommendations, try-on
 * - Developer B (Marketplace & Adaptation): garments, listings, retail/resale/rental, tailor cards
 */
export const ESTIMATED_FIT_DISCLAIMER =
  "Compatibility scores and fit notes are AI/rule-based estimates based on available data and are not a guarantee of physical fit or comfort.";
