import {
  Button,
  Card,
  EmptyState,
  PageHeader,
  SparkIcon,
} from "../../components/ui";
import { ROUTES } from "../../config/navigation";

export default function TryOnPage() {
  return (
    <div className="mx-auto max-w-7xl px-5 py-12 sm:px-8 sm:py-16 lg:px-10">
      <PageHeader
        eyebrow="Virtual Try-On"
        title="Preview how a garment looks on you."
        description="Dedicated workspace for the upcoming Clothsy AI API virtual try-on experience — designed with clear photo consent and server-side key protection."
        statusLabel="Placeholder · Clothsy AI Pending"
        actions={
          <Button to={ROUTES.compare} variant="secondary">
            Go to Compare
          </Button>
        }
      />

      <div className="grid grid-cols-1 gap-8 lg:grid-cols-12">
        <div className="lg:col-span-7">
          <EmptyState
            icon={<SparkIcon className="h-6 w-6" />}
            badge="Module: features/try-on"
            title="Virtual Try-On Studio Placeholder"
            description="No photos are uploaded or processed yet. Server-side Clothsy AI integration, consent workflow, and side-by-side result caching will be built inside this module."
            action={
              <>
                <Button to={ROUTES.discover}>Back to Discover</Button>
                <Button to={ROUTES.status} variant="secondary">
                  Check Backend Status
                </Button>
              </>
            }
          />
        </div>

        <div className="lg:col-span-5">
          <Card>
            <h2 className="font-serif text-xl font-normal text-charcoal">
              Privacy &amp; Responsible Use
            </h2>
            <ul className="mt-4 space-y-2.5 text-sm text-charcoal-muted leading-relaxed">
              <li>Only photos of consenting adults will be supported.</li>
              <li>No images of minors are permitted.</li>
              <li>
                API keys remain strictly server-side and are never exposed in
                the browser.
              </li>
              <li>
                Photo guidance will help ensure clear, accurate try-on results.
              </li>
            </ul>
          </Card>
        </div>
      </div>
    </div>
  );
}
