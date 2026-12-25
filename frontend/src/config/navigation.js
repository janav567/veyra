export const ROUTES = {
  home: "/",
  profile: "/profile",
  analyze: "/analyze",
  confirm: "/confirm",
  discover: "/discover",
  compare: "/compare",
  decision: "/decision",
  tryOn: "/try-on",
  shop: "/shop",
  resale: "/resale",
  rental: "/rental",
  status: "/status",
};

export const PRIMARY_NAV_LINKS = [];
export const UTILITY_NAV_LINKS = [];
export const ALL_NAV_LINKS = [];

export const FOOTER_SECTIONS = [
  {
    heading: "Studio & System",
    links: [
      { label: "Try-On Studio", to: ROUTES.tryOn },
      { label: "System Status", to: ROUTES.status },
    ],
  },
  {
    heading: "Filtered Routes",
    links: [
      { label: "Adapt Existing (Own)", to: `${ROUTES.discover}?route=own` },
      { label: "Pre-owned (Resale)", to: `${ROUTES.discover}?route=preowned` },
      { label: "Rental", to: `${ROUTES.discover}?route=rental` },
      { label: "Buy New (Retail)", to: `${ROUTES.discover}?route=new` },
    ],
  },
];
