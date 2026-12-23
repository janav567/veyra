from enum import StrEnum


class GarmentCategory(StrEnum):
    TOP = "top"
    SHIRT = "shirt"
    DRESS = "dress"
    TROUSERS = "trousers"
    SKIRT = "skirt"
    JACKET = "jacket"
    BLAZER = "blazer"
    COAT = "coat"
    OUTERWEAR = "outerwear"
    KNITWEAR = "knitwear"
    ETHNIC_WEAR = "ethnic_wear"
    CO_ORD = "co_ord"
    JUMPSUIT = "jumpsuit"
    OTHER = "other"


class ChannelType(StrEnum):
    RETAIL = "retail"
    RESALE = "resale"
    RENTAL = "rental"


class RecommendationChannel(StrEnum):
    RETAIL = "retail"
    RESALE = "resale"
    RENTAL = "rental"
    ADAPTATION = "adaptation"


class GarmentCondition(StrEnum):
    NEW_WITH_TAGS = "new_with_tags"
    NEW_WITHOUT_TAGS = "new_without_tags"
    LIKE_NEW = "like_new"
    GENTLY_USED = "gently_used"
    GOOD = "good"
    FAIR = "fair"


class FitType(StrEnum):
    SLIM = "slim"
    TAILORED = "tailored"
    REGULAR = "regular"
    RELAXED = "relaxed"
    OVERSIZED = "oversized"
    ADJUSTABLE = "adjustable"


class StretchLevel(StrEnum):
    NONE = "none"
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"


class ClosureType(StrEnum):
    NONE_PULL_ON = "none_pull_on"
    BUTTONS = "buttons"
    ZIPPER = "zipper"
    MAGNETIC = "magnetic"
    VELCRO = "velcro"
    SNAPS = "snaps"
    TIE_WRAP = "tie_wrap"
    HOOKS = "hooks"
    MIXED = "mixed"
    OTHER = "other"


class ClosurePosition(StrEnum):
    FRONT = "front"
    SIDE = "side"
    BACK = "back"
    SHOULDER = "shoulder"
    WAIST = "waist"
    FULL_OPENING = "full_opening"
    NONE = "none"
    OTHER = "other"


class AccessibilityFeature(StrEnum):
    MAGNETIC_CLOSURE = "magnetic_closure"
    FRONT_OPENING = "front_opening"
    SIDE_OPENING = "side_opening"
    WIDE_OPENING = "wide_opening"
    EASY_GRIP_PULL = "easy_grip_pull"
    PULL_ON_NO_FASTENING = "pull_on_no_fastening"
    ELASTIC_WAIST = "elastic_waist"
    ADJUSTABLE_STRAPS = "adjustable_straps"
    TAG_FREE = "tag_free"
    FLAT_SEAMS = "flat_seams"
    SOFT_LINING = "soft_lining"
    SEATED_FIT_FRIENDLY = "seated_fit_friendly"
    ADAPTIVE_BACK_RISE = "adaptive_back_rise"
    SENSORY_FRIENDLY = "sensory_friendly"
    ONE_HANDED_DRESSING = "one_handed_dressing"
    GENEROUS_ARMHOLE = "generous_armhole"


class AvailabilityStatus(StrEnum):
    AVAILABLE = "available"
    RESERVED = "reserved"
    UNAVAILABLE = "unavailable"
    SOLD = "sold"


class CompatibilityLevel(StrEnum):
    STRONG_MATCH = "strong_match"
    PARTIAL_MATCH = "partial_match"
    NEEDS_ADAPTATION = "needs_adaptation"
    UNLIKELY_MATCH = "unlikely_match"
    INSUFFICIENT_DATA = "insufficient_data"


class UncertaintyLevel(StrEnum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"


class TryOnStatus(StrEnum):
    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


class ModificationDifficulty(StrEnum):
    SIMPLE = "simple"
    MODERATE = "moderate"
    COMPLEX = "complex"
    PROFESSIONAL_ONLY = "professional_only"
