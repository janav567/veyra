import {
  ArrowRightIcon,
  Button,
  Card,
  EmptyState,
  PageHeader,
  UploadIcon,
} from "../../components/ui";
import { ROUTES } from "../../config/navigation";

export default function DiscoverPage() {
  return (
    <div className="mx-auto max-w-7xl px-5 py-12 sm:px-8 sm:py-16 lg:px-10">
      <PageHeader
        eyebrow="AI Fashion Discovery"
        title="Discover garments shaped around you."
        description="Upload a reference garment and pair it with your body measurements, dressing accessibility needs, and budget to receive cross-channel matches and 'The Closest Yes' explanations."
        statusLabel="Placeholder · AI Pending"
        actions={
          <Button to={ROUTES.profile} variant="secondary">
            Go to Profile
          </Button>
        }
      />

      <div className="grid grid-cols-1 gap-8 lg:grid-cols-12">
        <div className="lg:col-span-7">
          <EmptyState
            icon={<UploadIcon className="h-6 w-6" />}
            badge="Module: features/discovery"
            title="Reference Garment Upload Workspace"
            description="Drag-and-drop image upload, vision AI garment attribute extraction, and recommendation ranking will be implemented in upcoming tasks."
            action={
              <>
                <Button to={ROUTES.shop}>Browse Retail Placeholder</Button>
                <Button to={ROUTES.tryOn} variant="secondary">
                  Preview Virtual Try-On
                </Button>
              </>
            }
          />
        </div>

        <div className="lg:col-span-5 space-y-4">
          <Card>
            <h2 className="font-serif text-xl font-normal text-charcoal">
              Planned Evaluation Criteria
            </h2>
            <ul className="mt-4 space-y-3 text-sm text-charcoal-muted">
              <li className="border-b border-sand/60 pb-2.5">
                <span className="font-medium text-charcoal">Inclusive Fit:</span>{" "}
                Measurement comparison beyond brand size labels.
              </li>
              <li className="border-b border-sand/60 pb-2.5">
                <span className="font-medium text-charcoal">Dressability:</span>{" "}
                Fastening ease, mobility, and seated comfort alignment.
              </li>
              <li className="border-b border-sand/60 pb-2.5">
                <span className="font-medium text-charcoal">Budget Fit:</span>{" "}
                Comparing buy-new, resale, rental, and adaptation costs.
              </li>
              <li>
                <span className="font-medium text-charcoal">The Closest Yes:</span>{" "}
                Actionable suggestions for near-matches instead of dead ends.
              </li>
            </ul>
            <div className="mt-6">
              <Button to={ROUTES.compare} variant="ghost" size="sm" className="px-0">
                View Comparison Layout
                <ArrowRightIcon />
              </Button>
            </div>
          </Card>
        </div>
      </div>
    </div>
  );
}
