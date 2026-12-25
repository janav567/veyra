import { Badge, Button, Card } from "../../components/ui";
import { ROUTES } from "../../config/navigation";

function statusTone(status) {
  switch (status) {
    case "fits":
    case "easy":
    case "within":
      return "success";
    case "needs_change":
    case "loose":
      return "warning";
    case "blocked":
    case "tight":
    case "over":
      return "danger";
    default:
      return "neutral";
  }
}

function formatStatusLabel(status) {
  if (!status) return "Unknown";
  return status.replace(/_/g, " ");
}

function formatInr(value) {
  if (value === null || value === undefined) return "Not provided";
  return `INR ${Number(value).toFixed(2)}`;
}

export function EvaluationResult({ result, onEdit, onReset }) {
  return (
    <section aria-live="polite" className="space-y-6">
      <Card className="space-y-5">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <p className="text-xs font-medium tracking-wide text-forest">
              Deterministic Evaluation
            </p>
            <h2 className="mt-1 font-serif text-2xl sm:text-3xl font-normal text-charcoal">
              Garment Fit &amp; Dressing Summary
            </h2>
          </div>
          <Badge tone={result.uncertainty === "low" ? "success" : "warning"}>
            Uncertainty: {formatStatusLabel(result.uncertainty)}
          </Badge>
        </div>

        <div className="stitch-line pt-4 grid grid-cols-1 gap-4 sm:grid-cols-3">
          <div className="rounded-xl border border-sand bg-ivory p-4">
            <p className="text-xs text-charcoal-muted">
              Size Fit
            </p>
            <div className="mt-2">
              <Badge swingTag tone={statusTone(result.size_status)}>
                {formatStatusLabel(result.size_status)}
              </Badge>
            </div>
          </div>

          <div className="rounded-xl border border-sand bg-ivory p-4">
            <p className="text-xs text-charcoal-muted">
              Dressing Ease
            </p>
            <div className="mt-2">
              <Badge swingTag tone={statusTone(result.dressing_status)}>
                {formatStatusLabel(result.dressing_status)}
              </Badge>
            </div>
          </div>

          <div className="rounded-xl border border-sand bg-ivory p-4">
            <p className="text-xs text-charcoal-muted">
              Budget
            </p>
            <div className="mt-2">
              <Badge swingTag tone={statusTone(result.budget_status)}>
                {formatStatusLabel(result.budget_status)}
              </Badge>
            </div>
          </div>
        </div>
      </Card>

      {/* Size breakdown */}
      <Card className="space-y-4">
        <h3 className="font-serif text-xl font-normal text-charcoal">
          Size &amp; Ease Breakdown
        </h3>
        {result.size?.evaluated_size_label && (
          <p className="text-sm text-charcoal-muted">
            Evaluated size label:{" "}
            <strong className="text-charcoal">
              {result.size.evaluated_size_label}
            </strong>
          </p>
        )}
        <ul className="space-y-3">
          {result.size?.dimensions?.map((dim) => (
            <li
              key={dim.dimension}
              className="flex flex-col gap-1.5 rounded-xl border border-sand/70 bg-ivory/60 p-4 sm:flex-row sm:items-center sm:justify-between"
            >
              <div>
                <p className="text-sm font-medium capitalize text-charcoal">
                  {dim.dimension}
                </p>
                <p className="text-sm text-charcoal-muted">{dim.reason}</p>
              </div>
              <Badge tone={statusTone(dim.status)} className="self-start sm:self-center">
                {formatStatusLabel(dim.status)}
              </Badge>
            </li>
          ))}
        </ul>
      </Card>

      {/* Dressing breakdown */}
      <Card className="space-y-4">
        <h3 className="font-serif text-xl font-normal text-charcoal">
          Dressing Breakdown
        </h3>
        <ul className="space-y-3">
          {result.dressing?.checks?.map((check, idx) => (
            <li
              key={`${check.factor}-${idx}`}
              className="flex flex-col gap-1.5 rounded-xl border border-sand/70 bg-ivory/60 p-4 sm:flex-row sm:items-center sm:justify-between"
            >
              <div>
                <p className="text-sm font-medium capitalize text-charcoal">
                  {check.factor.replace(/_/g, " ")}
                </p>
                <p className="text-sm text-charcoal-muted">{check.reason}</p>
              </div>
              <Badge tone={statusTone(check.status)} className="self-start sm:self-center">
                {formatStatusLabel(check.status)}
              </Badge>
            </li>
          ))}
        </ul>
      </Card>

      {/* Alterations */}
      <Card className="space-y-4">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <h3 className="font-serif text-xl font-normal text-charcoal">
            Alteration Suggestions
          </h3>
          <Badge tone={result.alterations_allowed ? "accent" : "neutral"}>
            {result.alterations_allowed ? "Allowed" : "Not applied"}
          </Badge>
        </div>

        {result.suggested_alterations?.length > 0 ? (
          <ul className="space-y-3">
            {result.suggested_alterations.map((alt, idx) => (
              <li
                key={`${alt.title}-${idx}`}
                className="rounded-xl border border-sand/80 bg-ivory/60 p-4 space-y-1.5"
              >
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <p className="text-sm font-semibold text-charcoal">
                    {alt.title}
                  </p>
                  <span className="text-sm font-medium text-forest">
                    Sample cost: {formatInr(alt.estimated_cost_inr)}
                  </span>
                </div>
                <p className="text-sm text-charcoal-muted">{alt.description}</p>
                <p className="text-xs text-charcoal-muted">
                  Difficulty: {formatStatusLabel(alt.difficulty)} · Tailor review
                  required
                </p>
              </li>
            ))}
          </ul>
        ) : (
          <p className="text-sm text-charcoal-muted">
            No alterations were suggested for this listing.
          </p>
        )}
      </Card>

      {/* Budget */}
      <Card className="space-y-4">
        <h3 className="font-serif text-xl font-normal text-charcoal">
          Budget Breakdown
        </h3>
        <dl className="grid grid-cols-1 gap-3 text-sm sm:grid-cols-2">
          <div className="rounded-xl border border-sand/70 bg-ivory/60 p-3.5">
            <dt className="text-charcoal-muted">
              {result.budget?.is_rental ? "Rental fee" : "Listing price"}
            </dt>
            <dd className="mt-1 font-medium text-charcoal">
              {formatInr(result.budget?.base_price_inr)}
            </dd>
          </div>
          <div className="rounded-xl border border-sand/70 bg-ivory/60 p-3.5">
            <dt className="text-charcoal-muted">Sample alterations</dt>
            <dd className="mt-1 font-medium text-charcoal">
              {formatInr(result.budget?.estimated_alteration_cost_inr)}
            </dd>
          </div>
          <div className="rounded-xl border border-sand/70 bg-ivory/60 p-3.5">
            <dt className="text-charcoal-muted">Total compared to budget</dt>
            <dd className="mt-1 font-medium text-charcoal">
              {formatInr(result.budget?.total_cost_inr)}
            </dd>
          </div>
          <div className="rounded-xl border border-sand/70 bg-ivory/60 p-3.5">
            <dt className="text-charcoal-muted">Your budget limit</dt>
            <dd className="mt-1 font-medium text-charcoal">
              {formatInr(result.budget?.budget_limit_inr)}
            </dd>
          </div>
        </dl>

        {result.budget?.security_deposit_inr !== null &&
          result.budget?.security_deposit_inr !== undefined && (
            <div className="rounded-xl border border-amber-200 bg-amber-50 p-3.5 text-sm text-amber-900">
              <strong>Refundable security deposit (shown separately):</strong>{" "}
              {formatInr(result.budget.security_deposit_inr)} — excluded from
              the budget total above.
            </div>
          )}

        {result.budget?.reasons?.length > 0 && (
          <ul className="list-disc space-y-1 pl-5 text-sm text-charcoal-muted">
            {result.budget.reasons.map((reason) => (
              <li key={reason}>{reason}</li>
            ))}
          </ul>
        )}
      </Card>

      {result.missing_information?.length > 0 && (
        <Card padding="sm" className="bg-sand-light/60">
          <p className="text-xs font-medium uppercase tracking-wider text-charcoal">
            Missing information
          </p>
          <p className="mt-1 text-sm text-charcoal-muted">
            {result.missing_information.join(", ")}
          </p>
        </Card>
      )}

      <p className="text-xs text-charcoal-muted leading-relaxed">
        {result.disclaimer}
      </p>

      <div className="flex flex-col gap-3 sm:flex-row sm:flex-wrap">
        <Button
          to={ROUTES.discover}
          size="lg"
          className="min-h-[52px] w-full sm:w-auto"
        >
          Find Matching Options on Discover
        </Button>
        <Button
          to={ROUTES.compare}
          size="lg"
          variant="secondary"
          className="min-h-[52px] w-full sm:w-auto"
        >
          Compare &amp; Tailor Card
        </Button>
        <Button
          type="button"
          size="lg"
          variant="secondary"
          onClick={onEdit}
          className="min-h-[52px] w-full sm:w-auto"
        >
          Edit &amp; Re-evaluate
        </Button>
        <Button
          type="button"
          size="lg"
          variant="ghost"
          onClick={onReset}
          className="min-h-[52px] w-full sm:w-auto"
        >
          Analyze Another Garment
        </Button>
      </div>
    </section>
  );
}
