import {
  Button,
  Card,
  EmptyState,
  PageHeader,
} from "../../components/ui";
import { ROUTES } from "../../config/navigation";

const ADAPTATION_CATEGORIES = [
  {
    title: "Adaptive Fastenings",
    description:
      "Placeholder space for magnetic buttons, front-opening conversions, Velcro seams, and easy-pull zipper rings.",
  },
  {
    title: "Fit & Tailoring",
    description:
      "Placeholder space for hemming, waist adjustments, sleeve shortening, and seated-comfort back-rise edits.",
  },
  {
    title: "Sensory & Fabric Ease",
    description:
      "Placeholder space for tag-free finishes, flat seams, soft linings, and breathable stretch panel suggestions.",
  },
];

export default function AdaptPage() {
  return (
    <div className="mx-auto max-w-7xl px-5 py-12 sm:px-8 sm:py-16 lg:px-10">
      <PageHeader
        eyebrow="Adaptation & Alterations"
        title="Make great clothes work for your body."
        description="Explore adaptive clothing features and practical tailoring steps that turn near-miss garments into 'The Closest Yes'."
        statusLabel="Placeholder · Logic Pending"
        actions={
          <Button to={ROUTES.discover} variant="secondary">
            Return to Discover
          </Button>
        }
      />

      <div className="grid grid-cols-1 gap-6 md:grid-cols-3">
        {ADAPTATION_CATEGORIES.map((category) => (
          <Card key={category.title}>
            <p className="text-[11px] font-medium uppercase tracking-[0.2em] text-forest">
              Planned Category
            </p>
            <h2 className="mt-3 font-serif text-xl font-normal text-charcoal">
              {category.title}
            </h2>
            <p className="mt-2.5 text-sm text-charcoal-muted leading-relaxed">
              {category.description}
            </p>
          </Card>
        ))}
      </div>

      <div className="mt-8">
        <EmptyState
          badge="Module: features/adaptation"
          title="Alteration guidance engine coming soon"
          description="Tailoring cost estimates, local alteration matching, and garment modification recommendations will connect here in future tasks."
          action={
            <Button to={ROUTES.wardrobe} variant="secondary">
              View Personal Wardrobe
            </Button>
          }
        />
      </div>
    </div>
  );
}
