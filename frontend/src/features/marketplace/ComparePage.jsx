import {
  Button,
  Card,
  EmptyState,
  PageHeader,
} from "../../components/ui";
import { ROUTES } from "../../config/navigation";

export default function ComparePage() {
  return (
    <div className="mx-auto max-w-7xl px-5 py-12 sm:px-8 sm:py-16 lg:px-10">
      <PageHeader
        eyebrow="Garment Comparison"
        title="Compare options side by side."
        description="Evaluate two garments across size match, dressing accessibility, budget impact, sustainability pathway, and virtual try-on previews."
        statusLabel="Placeholder · Comparison Pending"
        actions={
          <Button to={ROUTES.discover} variant="secondary">
            Find Garments
          </Button>
        }
      />

      <div className="grid grid-cols-1 gap-6 md:grid-cols-2">
        {["Selection A", "Selection B"].map((slot) => (
          <Card key={slot} padding="lg" className="border-dashed bg-surface/70">
            <p className="text-xs font-medium uppercase tracking-[0.2em] text-forest">
              {slot}
            </p>
            <h2 className="mt-2 font-serif text-2xl font-normal text-charcoal">
              No garment selected
            </h2>
            <p className="mt-2.5 text-sm text-charcoal-muted leading-relaxed">
              Comparison criteria (measurements, dressability score, price
              across retail/resale/rental, and alteration notes) will appear
              here in a future task.
            </p>
          </Card>
        ))}
      </div>

      <div className="mt-8">
        <EmptyState
          badge="Module: features/marketplace"
          title="Side-by-side comparison state is ready for data"
          description="Select sample garments from Retail, Resale, or Rental once catalog state and recommendation APIs are wired up."
          action={
            <>
              <Button to={ROUTES.productDetail("sample-a")}>
                Sample Product A
              </Button>
              <Button to={ROUTES.productDetail("sample-b")} variant="secondary">
                Sample Product B
              </Button>
            </>
          }
        />
      </div>
    </div>
  );
}
