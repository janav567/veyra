export const ROUTES = {
  home: "/",
  discover: "/discover",
  shop: "/shop",
  resale: "/resale",
  rental: "/rental",
  profile: "/profile",
  tryOn: "/try-on",
  compare: "/compare",
  status: "/status",
};

export const PRIMARY_NAV_LINKS = [
  { label: "Profile", to: ROUTES.profile },
  { label: "Discover", to: ROUTES.discover },
  { label: "Compare", to: ROUTES.compare },
  { label: "Try-On", to: ROUTES.tryOn },
];

export const UTILITY_NAV_LINKS = [];

export const ALL_NAV_LINKS = [...PRIMARY_NAV_LINKS];

export const FOOTER_SECTIONS = [
  {
    heading: "Core Journey",
    links: [
      { label: "1. Dressing Profile", to: ROUTES.profile },
      { label: "2. Discover Board", to: ROUTES.discover },
      { label: "3. Compare & Tailor Card", to: ROUTES.compare },
      { label: "4. Virtual Try-On", to: ROUTES.tryOn },
    ],
  },
  {
    heading: "Filtered Routes",
    links: [
      { label: "Own Wardrobe", to: `${ROUTES.discover}?route=own` },
      { label: "Pre-owned (Resale)", to: `${ROUTES.discover}?route=preowned` },
      { label: "Rental", to: `${ROUTES.discover}?route=rental` },
      { label: "New (Retail)", to: `${ROUTES.discover}?route=new` },
    ],
  },
  {
    heading: "System",
    links: [{ label: "API Status", to: ROUTES.status }],
  },
];
