import { Link } from "react-router-dom";
import {
  ArrowRightIcon,
  Badge,
  Button,
  Card,
  EmptyState,
  PageHeader,
} from "../../components/ui";
import { ROUTES } from "../../config/navigation";

const CHANNEL_CONFIG = {
  shop: {
    eyebrow: "Retail · Buy New",
    title: "Inclusive Retail Collection",
    description:
      "Curated new garments designed with extended sizing, thoughtful drape, and transparent measurement data.",
    emptyTitle: "Retail catalog integration coming soon",
    sampleId: "retail-sample-01",
    sampleLabel: "Structured Linen Overshirt (Placeholder)",
  },
  resale: {
    eyebrow: "Resale · Pre-Owned",
    title: "Circular Pre-Owned Edit",
    description:
      "Second-life clothing evaluated for verified measurements, garment condition, and value compared to buying new.",
    emptyTitle: "Resale listings integration coming soon",
    sampleId: "resale-sample-01",
    sampleLabel: "Tailored Wool Blazer (Placeholder)",
  },
  rental: {
    eyebrow: "Rental · Wear & Return",
    title: "Flexible Rental Wardrobe",
    description:
      "Occasion and seasonal garments available to rent so great style stays accessible without permanent waste.",
    emptyTitle: "Rental catalog integration coming soon",
    sampleId: "rental-sample-01",
    sampleLabel: "Wrap Midi Dress (Placeholder)",
  },
};

export default function MarketplacePage({ channel = "shop" }) {
  const config = CHANNEL_CONFIG[channel] || CHANNEL_CONFIG.shop;

  return (
    <div className="mx-auto max-w-7xl px-5 py-12 sm:px-8 sm:py-16 lg:px-10">
      <PageHeader
        eyebrow={config.eyebrow}
        title={config.title}
        description={config.description}
        statusLabel="Placeholder · Catalog Pending"
        actions={
          <Button to={ROUTES.discover}>
            Discover Matches
            <ArrowRightIcon />
          </Button>
        }
      />

      <EmptyState
        badge="Module: features/marketplace"
        title={config.emptyTitle}
        description="Real product data, inclusive size filters, condition indicators, and recommendation scoring will connect here in future tasks. Use the sample route link below to inspect the product detail framework."
        action={
          <>
            <Button to={ROUTES.productDetail(config.sampleId)}>
              Open Sample Product Detail
            </Button>
            <Button to={ROUTES.compare} variant="secondary">
              Go to Compare
            </Button>
          </>
        }
      />

      <div className="mt-8 grid grid-cols-1 gap-6 sm:grid-cols-2 lg:grid-cols-3">
        {[1, 2, 3].map((slot) => {
          const itemId = `${channel}-sample-0${slot}`;
          return (
            <Link
              key={itemId}
              to={ROUTES.productDetail(itemId)}
              className="group block rounded-2xl focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-forest"
            >
              <Card interactive padding="sm" className="h-full">
                <div className="flex aspect-[4/3] items-center justify-center rounded-xl border border-dashed border-sand bg-ivory text-xs uppercase tracking-[0.2em] text-charcoal-muted">
                  Local Placeholder #{slot}
                </div>
                <div className="mt-4 flex items-center justify-between gap-2">
                  <Badge tone="neutral">{channel}</Badge>
                  <span className="text-xs text-charcoal-muted">
                    No live data
                  </span>
                </div>
                <h2 className="mt-3 font-serif text-lg font-normal text-charcoal group-hover:text-forest transition-colors">
                  {config.sampleLabel}
                </h2>
                <p className="mt-1.5 text-xs text-charcoal-muted">
                  Click to preview route: /product/{itemId}
                </p>
              </Card>
            </Link>
          );
        })}
      </div>
    </div>
  );
}
