import { useNavigate } from "react-router-dom";
import shirtEditorial from "../assets/shirt-editorial.svg";
import { ArrowRightIcon, Badge, Button } from "../components/ui";
import { ROUTES } from "../config/navigation";
import { useJourney } from "../features/journey/JourneyContext";

const PATHWAYS = [
  {
    step: "01",
    name: "Buy new",
    detail:
      "Evaluate retail pieces by chest, waist, and shoulder ease rather than inconsistent size labels.",
  },
  {
    step: "02",
    name: "Pre-owned",
    detail:
      "Surface second-hand garments checked against your dressing needs and purchase budget.",
  },
  {
    step: "03",
    name: "Rent",
    detail:
      "Filter occasion wear with rental fees and refundable deposits shown separately.",
  },
  {
    step: "04",
    name: "Adapt your own",
    detail:
      "Turn near-miss garments into wearable staples with practical Tailor Cards and safety checks.",
  },
];

export default function HomePage() {
  const navigate = useNavigate();
  const { startSampleJourney } = useJourney();

  function handleTrySample() {
    startSampleJourney();
    navigate(ROUTES.confirm);
  }

  return (
    <div>
      {/* Editorial asymmetric hero */}
      <section className="mx-auto max-w-7xl px-5 pt-10 pb-16 sm:px-8 sm:pt-14 sm:pb-24 lg:px-10">
        <div className="grid grid-cols-1 items-start gap-10 lg:grid-cols-12 lg:gap-14">
          <div className="lg:col-span-6 lg:pt-8">
            <p className="text-sm font-medium text-forest">
              Inclusive fit &amp; adaptive clothing discovery
            </p>
            <h1 className="mt-4 font-serif text-4xl sm:text-5xl lg:text-[3.75rem] font-normal tracking-tight text-charcoal leading-[1.06]">
              Clothes that fit your body and how you dress.
            </h1>
            <p className="mt-6 max-w-xl text-base sm:text-lg text-charcoal-muted leading-relaxed">
              VEYRA checks garment measurements, fastenings, and budget across
              new, pre-owned, rental, and your own wardrobe — showing what
              works now and what a simple alteration can fix.
            </p>

            <div className="mt-8 flex flex-wrap items-center gap-4">
              <Button to={ROUTES.analyze} size="lg">
                Start
                <ArrowRightIcon />
              </Button>
              <Button
                type="button"
                variant="secondary"
                size="lg"
                onClick={handleTrySample}
              >
                Try the sample
              </Button>
            </div>

            <div className="stitch-line mt-10 pt-5 flex flex-wrap items-center justify-between gap-4 text-xs text-charcoal-muted">
              <span>Measurements stay in your browser</span>
              <span>Sample journey needs no setup</span>
            </div>
          </div>

          <div className="lg:col-span-6">
            <figure className="overflow-hidden rounded-2xl border border-sand bg-surface p-4 sm:p-5">
              <img
                src={shirtEditorial}
                alt="Editorial illustration of a classic cotton button-down shirt with center-front placket stitching"
                className="mx-auto max-h-[380px] lg:max-h-[440px] w-full rounded-xl border border-sand/60 bg-ivory object-contain"
              />
              <figcaption className="mt-3 text-xs text-charcoal-muted">
                Classic Cotton Shirt · Front placket &amp; woven fit
              </figcaption>
            </figure>
          </div>
        </div>
      </section>

      {/* One real example: a shirt, what blocks it, and the change that makes it work */}
      <section className="mx-auto max-w-7xl px-5 py-12 sm:px-8 sm:py-16 lg:px-10">
        <div className="stitch-line pt-12 grid grid-cols-1 gap-10 lg:grid-cols-12 lg:items-start">
          <div className="lg:col-span-4">
            <p className="text-sm font-medium text-forest">The Closest Yes</p>
            <h2 className="mt-2 font-serif text-3xl font-normal text-charcoal leading-tight">
              One shirt, two verdicts.
            </h2>
            <p className="mt-3 text-sm text-charcoal-muted leading-relaxed">
              Instead of silently hiding a near-miss garment, VEYRA explains the
              exact barrier and the alteration that resolves it.
            </p>
          </div>

          <div className="lg:col-span-8 rounded-2xl border border-sand bg-surface p-6 sm:p-8 space-y-6">
            <div className="flex flex-wrap items-baseline justify-between gap-3">
              <div>
                <h3 className="font-serif text-2xl font-normal text-charcoal">
                  Classic Cotton Button-Down Shirt
                </h3>
                <p className="mt-1 text-sm text-charcoal-muted">
                  Chest ease +10 cm · Front opening · Woven cotton (no stretch)
                </p>
              </div>
              <span className="text-sm font-medium text-charcoal">
                Evaluated for one-handed / limited grip
              </span>
            </div>

            <div className="stitch-line pt-5 grid grid-cols-1 gap-6 md:grid-cols-2">
              <div className="space-y-2.5">
                <Badge swingTag tone="danger">
                  Blocked · Small front buttons
                </Badge>
                <p className="text-sm text-charcoal-muted leading-relaxed">
                  Standard 10 mm buttons require two-handed pinch grip to thread
                  through buttonholes, blocking independent dressing.
                </p>
              </div>

              <div className="space-y-2.5">
                <Badge swingTag tone="warning">
                  Needs change · Magnetic snaps or hook-and-loop
                </Badge>
                <p className="text-sm text-charcoal-muted leading-relaxed">
                  Replacing buttons with concealed magnetic snaps (when no
                  implanted medical device is present) or hook-and-loop tabs
                  behind a mock placket makes the shirt easy to fasten one-handed.
                </p>
              </div>
            </div>
          </div>
        </div>
      </section>

      {/* Four connected pathways — non-card editorial index */}
      <section className="mx-auto max-w-7xl px-5 py-12 sm:px-8 sm:py-16 lg:px-10">
        <div className="stitch-line pt-12 grid grid-cols-1 gap-10 lg:grid-cols-12">
          <div className="lg:col-span-4">
            <p className="text-sm font-medium text-forest">
              One continuous journey
            </p>
            <h2 className="mt-2 font-serif text-3xl font-normal text-charcoal leading-tight">
              Four ways a garment can work for you.
            </h2>
            <div className="mt-6">
              <Button to={ROUTES.analyze} variant="secondary">
                Choose a garment
                <ArrowRightIcon />
              </Button>
            </div>
          </div>

          <div className="lg:col-span-8 divide-y divide-sand/80 border-y border-sand/80">
            {PATHWAYS.map((item) => (
              <div
                key={item.step}
                className="py-5 grid grid-cols-1 gap-2 sm:grid-cols-12 sm:items-baseline"
              >
                <span className="sm:col-span-2 text-xs font-medium text-forest">
                  {item.step}
                </span>
                <h3 className="sm:col-span-4 font-serif text-xl font-normal text-charcoal">
                  {item.name}
                </h3>
                <p className="sm:col-span-6 text-sm text-charcoal-muted leading-relaxed">
                  {item.detail}
                </p>
              </div>
            ))}
          </div>
        </div>
      </section>
    </div>
  );
}
