import {
  Badge,
  Button,
  Card,
  ErrorState,
  LoadingState,
  PageHeader,
} from "../components/ui";
import { useHealth } from "../hooks/useHealth";

export default function StatusPage() {
  const { status, data, error, refresh } = useHealth();

  return (
    <div className="mx-auto max-w-4xl px-5 py-12 sm:px-8 sm:py-16 lg:px-10">
      <PageHeader
        eyebrow="System Diagnostics"
        title="Backend Connection Status"
        description="Live health check verifying direct communication between the VEYRA frontend and the FastAPI backend at GET /api/health."
        statusLabel="Task T1 Preserved"
        actions={
          <Button
            onClick={refresh}
            disabled={status === "loading"}
            variant="secondary"
          >
            {status === "loading" ? "Checking…" : "Retry health check"}
          </Button>
        }
      />

      {status === "loading" && (
        <LoadingState
          label="Checking backend connection…"
          description="Requesting live status from GET /api/health."
        />
      )}

      {status === "error" && (
        <ErrorState
          title="Backend unreachable"
          message={error || "Unable to connect to the FastAPI backend."}
          onRetry={refresh}
          retryLabel="Retry health check"
        />
      )}

      {status === "connected" && data && (
        <Card padding="lg">
          <div className="flex flex-wrap items-center justify-between gap-4 border-b border-sand/80 pb-5">
            <div>
              <h2 className="font-serif text-2xl font-normal text-charcoal">
                API Health Response
              </h2>
              <p className="mt-1 text-sm text-charcoal-muted">
                Real JSON response received from the backend server.
              </p>
            </div>
            <Badge tone="success">Backend connected</Badge>
          </div>

          <dl className="mt-6 grid grid-cols-1 gap-4 sm:grid-cols-2">
            <div className="rounded-xl border border-sand/70 bg-ivory p-4">
              <dt className="text-xs uppercase tracking-[0.18em] text-charcoal-muted">
                Status
              </dt>
              <dd className="mt-1.5 text-base font-medium text-charcoal">
                {data.status}
              </dd>
            </div>
            <div className="rounded-xl border border-sand/70 bg-ivory p-4">
              <dt className="text-xs uppercase tracking-[0.18em] text-charcoal-muted">
                Service
              </dt>
              <dd className="mt-1.5 text-base font-medium text-charcoal">
                {data.service}
              </dd>
            </div>
            <div className="rounded-xl border border-sand/70 bg-ivory p-4">
              <dt className="text-xs uppercase tracking-[0.18em] text-charcoal-muted">
                Version
              </dt>
              <dd className="mt-1.5 text-base font-medium text-charcoal">
                {data.version}
              </dd>
            </div>
            <div className="rounded-xl border border-sand/70 bg-ivory p-4">
              <dt className="text-xs uppercase tracking-[0.18em] text-charcoal-muted">
                Environment
              </dt>
              <dd className="mt-1.5 text-base font-medium text-charcoal">
                {data.environment}
              </dd>
            </div>
          </dl>
        </Card>
      )}
    </div>
  );
}
