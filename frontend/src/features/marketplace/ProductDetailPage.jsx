import { useParams } from "react-router-dom";
import {
  Badge,
  Button,
  Card,
  PageHeader,
} from "../../components/ui";
import { ROUTES } from "../../config/navigation";

export default function ProductDetailPage() {
  const { id } = useParams();

  return (
    <div className="mx-auto max-w-7xl px-5 py-12 sm:px-8 sm:py-16 lg:px-10">
      <PageHeader
        eyebrow="Product Details"
        title={`Garment Placeholder — ${id}`}
        description="This dynamic route (/product/:id) reserves the layout for garment measurements, dressing accessibility notes, pricing across channels, and 'The Closest Yes' guidance."
        statusLabel="Placeholder · No Database Yet"
        actions={
          <Button to={ROUTES.shop} variant="secondary">
            Back to Retail
          </Button>
        }
      />

      <div className="grid grid-cols-1 gap-8 lg:grid-cols-12">
        <div className="lg:col-span-6">
          <Card padding="sm">
            <div className="flex aspect-[4/5] items-center justify-center rounded-xl border border-dashed border-sand bg-ivory text-center p-6">
              <div>
                <Badge tone="neutral">Garment Media Slot</Badge>
                <p className="mt-3 font-serif text-xl text-charcoal">
                  Image Placeholder
                </p>
                <p className="mt-1 text-xs text-charcoal-muted">
                  Product ID: {id}
                </p>
              </div>
            </div>
          </Card>
        </div>

        <div className="lg:col-span-6 space-y-6">
          <Card>
            <p className="text-xs font-medium uppercase tracking-[0.18em] text-forest">
              Module: features/marketplace
            </p>
            <h2 className="mt-2 font-serif text-2xl font-normal text-charcoal">
              Fit &amp; Dressability Breakdown
            </h2>
            <p className="mt-3 text-sm text-charcoal-muted leading-relaxed">
              Live database measurements, closure details, fabric stretch, and
              pricing will populate this panel once backend product schemas are
              introduced in a later task.
            </p>

            <dl className="mt-6 grid grid-cols-2 gap-4 text-sm">
              <div className="rounded-xl border border-sand/70 bg-ivory p-3.5">
                <dt className="text-xs uppercase tracking-wider text-charcoal-muted">
                  Channel
                </dt>
                <dd className="mt-1 font-medium text-charcoal">Pending</dd>
              </div>
              <div className="rounded-xl border border-sand/70 bg-ivory p-3.5">
                <dt className="text-xs uppercase tracking-wider text-charcoal-muted">
                  Fastening Ease
                </dt>
                <dd className="mt-1 font-medium text-charcoal">Pending</dd>
              </div>
              <div className="rounded-xl border border-sand/70 bg-ivory p-3.5">
                <dt className="text-xs uppercase tracking-wider text-charcoal-muted">
                  Measurements
                </dt>
                <dd className="mt-1 font-medium text-charcoal">Pending</dd>
              </div>
              <div className="rounded-xl border border-sand/70 bg-ivory p-3.5">
                <dt className="text-xs uppercase tracking-wider text-charcoal-muted">
                  Closest Yes Note
                </dt>
                <dd className="mt-1 font-medium text-charcoal">Pending</dd>
              </div>
            </dl>

            <div className="mt-6 flex flex-wrap gap-3">
              <Button to={ROUTES.tryOn}>Preview Try-On</Button>
              <Button to={ROUTES.compare} variant="secondary">
                Compare Garment
              </Button>
              <Button to={ROUTES.adapt} variant="ghost">
                Adaptation Options
              </Button>
            </div>
          </Card>
        </div>
      </div>
    </div>
  );
}
