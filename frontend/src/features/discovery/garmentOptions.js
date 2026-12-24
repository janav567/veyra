export const UPPER_BODY_CATEGORIES = [
  { value: "shirt", label: "Shirt" },
  { value: "top", label: "Top" },
  { value: "dress", label: "Dress" },
  { value: "knitwear", label: "Knitwear / Sweater" },
  { value: "jacket", label: "Jacket" },
  { value: "blazer", label: "Blazer" },
  { value: "coat", label: "Coat" },
  { value: "outerwear", label: "Outerwear" },
  { value: "ethnic_wear", label: "Ethnic wear (kurta/etc.)" },
  { value: "co_ord", label: "Co-ord" },
  { value: "jumpsuit", label: "Jumpsuit" },
  { value: "other", label: "Other upper-body" },
];

export const OPENING_OPTIONS = [
  { value: "full_front", label: "Full front" },
  { value: "partial_front", label: "Partial front" },
  { value: "wrap", label: "Wrap" },
  { value: "side", label: "Side" },
  { value: "pullover", label: "Pullover" },
  { value: "full_back", label: "Full back" },
  { value: "partial_back", label: "Partial back" },
  { value: "none", label: "No opening" },
  { value: "other", label: "Other" },
  { value: null, label: "Unknown" },
];

export const CLOSURE_OPTIONS = [
  { value: "buttons", label: "Buttons" },
  { value: "zipper", label: "Zipper" },
  { value: "velcro", label: "Velcro" },
  { value: "magnetic", label: "Magnetic" },
  { value: "snaps", label: "Snaps" },
  { value: "hooks", label: "Hooks" },
  { value: "tie_wrap", label: "Tie / wrap" },
  { value: "none_pull_on", label: "None (pull-on)" },
  { value: "mixed", label: "Mixed" },
  { value: "other", label: "Other" },
  { value: null, label: "Unknown" },
];

export const CLOSURE_POSITION_OPTIONS = [
  { value: "front", label: "Front" },
  { value: "side", label: "Side" },
  { value: "back", label: "Back" },
  { value: "shoulder", label: "Shoulder" },
  { value: "none", label: "None" },
  { value: null, label: "Unknown" },
];

export const NECKLINE_OPTIONS = [
  { value: "collar", label: "Collar" },
  { value: "crew", label: "Crew" },
  { value: "v_neck", label: "V-neck" },
  { value: "scoop", label: "Scoop" },
  { value: "boat", label: "Boat" },
  { value: "square", label: "Square" },
  { value: "wrap", label: "Wrap" },
  { value: "off_shoulder", label: "Off-shoulder" },
  { value: "mock_neck", label: "Mock neck" },
  { value: "turtleneck", label: "Turtleneck" },
  { value: "other", label: "Other" },
  { value: null, label: "Unknown" },
];

export const STRETCH_OPTIONS = [
  { value: "none", label: "None" },
  { value: "low", label: "Low" },
  { value: "medium", label: "Medium" },
  { value: "high", label: "High" },
  { value: null, label: "Unknown" },
];

export const LISTING_CHANNEL_OPTIONS = [
  { value: "retail", label: "Buy new (Retail)" },
  { value: "resale", label: "Pre-owned (Resale)" },
  { value: "rental", label: "Rental" },
];

export const ALTERATIONS_ALLOWED_OPTIONS = [
  { value: true, label: "Yes, allowed" },
  { value: false, label: "No" },
  { value: null, label: "Not sure" },
];

export const MAX_IMAGE_BYTES = 4 * 1024 * 1024;
export const ALLOWED_IMAGE_TYPES = ["image/jpeg", "image/png"];
