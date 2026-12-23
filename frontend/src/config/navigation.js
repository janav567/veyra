export const ROUTES = {
  home: "/",
  discover: "/discover",
  shop: "/shop",
  resale: "/resale",
  rental: "/rental",
  adapt: "/adapt",
  wardrobe: "/wardrobe",
  profile: "/profile",
  tryOn: "/try-on",
  compare: "/compare",
  productDetail: (id = ":id") => `/product/${id}`,
  status: "/status",
};

export const PRIMARY_NAV_LINKS = [
  { label: "Discover", to: ROUTES.discover },
  { label: "Shop", to: ROUTES.shop },
  { label: "Resale", to: ROUTES.resale },
  { label: "Rental", to: ROUTES.rental },
  { label: "Adapt", to: ROUTES.adapt },
];

export const UTILITY_NAV_LINKS = [
  { label: "Try-On", to: ROUTES.tryOn },
  { label: "Compare", to: ROUTES.compare },
  { label: "Wardrobe", to: ROUTES.wardrobe },
  { label: "Profile", to: ROUTES.profile },
];

export const ALL_NAV_LINKS = [...PRIMARY_NAV_LINKS, ...UTILITY_NAV_LINKS];

export const FOOTER_SECTIONS = [
  {
    heading: "Circular Channels",
    links: [
      { label: "Retail", to: ROUTES.shop },
      { label: "Resale", to: ROUTES.resale },
      { label: "Rental", to: ROUTES.rental },
      { label: "Adapt & Alter", to: ROUTES.adapt },
    ],
  },
  {
    heading: "Intelligence Studio",
    links: [
      { label: "AI Discovery", to: ROUTES.discover },
      { label: "Virtual Try-On", to: ROUTES.tryOn },
      { label: "Compare Garments", to: ROUTES.compare },
      { label: "Sample Product", to: ROUTES.productDetail("sample-01") },
    ],
  },
  {
    heading: "Personal",
    links: [
      { label: "Wardrobe", to: ROUTES.wardrobe },
      { label: "Fashion Profile", to: ROUTES.profile },
      { label: "System Status", to: ROUTES.status },
    ],
  },
];
