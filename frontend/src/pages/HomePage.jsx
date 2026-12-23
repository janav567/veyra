import { Link } from "react-router-dom";
import { ArrowRightIcon, Badge, Button, Card, SparkIcon, UploadIcon } from "../components/ui";
import { ROUTES } from "../config/navigation";

const CIRCULAR_CHANNELS = [
  {
    index: "01",
    title: "Retail",
    eyebrow: "Buy New",
    description:
      "Inclusive-sized and thoughtfully constructed garments from brands designed to fit real bodies without compromise.",
    to: ROUTES.shop,
    cta: "Explore Retail",
  },
  {
    index: "02",
    title: "Resale",
    eyebrow: "Pre-Owned",
    description:
      "Give quality garments a second life. Pre-loved pieces evaluated for measurements, condition, and budget fit.",
    to: ROUTES.resale,
    cta: "Explore Resale",
  },
  {
    index: "03",
    title: "Rental",
    eyebrow: "Wear & Return",
    description:
      "Occasion wear and seasonal silhouettes without permanent cost or wardrobe waste — flexible access for every event.",
    to: ROUTES.rental,
    cta: "Explore Rental",
  },
  {
    index: "04",
    title: "Adaptation",
    eyebrow: "Modify & Tailor",
    description:
      "Adaptive clothing options and practical alteration ideas — magnetic closures, side openings, and custom tailoring.",
    to: ROUTES.adapt,
    cta: "Explore Adaptation",
  },
];

const INCLUSIVITY_PILLARS = [
  {
    title: "Beyond Standard Size Labels",
    description:
      "Recommendations are designed around garment and body measurements — chest, waist, hip, torso, and drape — rather than inconsistent retail tags.",
  },
  {
    title: "Dressing Accessibility First",
    description:
      "Filter by fastening type, seated-comfort proportions, fabric stretch, and one-handed or assisted dressing needs from the very first search.",
  },
  {
    title: "The Closest Yes",
    description:
      "Instead of simply rejecting an unsuitable garment, VEYRA explains what could make it work — a minor alteration, a different size, or a pre-owned alternative.",
  },
];

export default function HomePage() {
  return (
    <div>
      {/* 2 & 3. Hero Section with Headline & Primary Discover CTA */}
      <section className="mx-auto max-w-7xl px-5 pt-12 pb-16 sm:px-8 sm:pt-16 sm:pb-24 lg:px-10 lg:pt-20">
        <div className="grid grid-cols-1 items-center gap-12 lg:grid-cols-12 lg:gap-16">
          <div className="lg:col-span-7">
            <Badge tone="accent">HackTheFashion Global&apos;26</Badge>
            <h1 className="mt-6 font-serif text-4xl sm:text-5xl lg:text-6xl xl:text-[4.25rem] font-normal tracking-tight text-charcoal leading-[1.06]">
              Fashion Without Barriers.
            </h1>
            <p className="mt-6 max-w-xl text-base sm:text-lg text-charcoal-muted leading-relaxed">
              An inclusive and sustainable fashion platform uniting retail,
              resale, rental, adaptive clothing, and inclusive sizing through
              one thoughtful discovery experience.
            </p>
            <div className="mt-8 flex flex-wrap items-center gap-4">
              <Button to={ROUTES.discover} size="lg">
                Start Discovering
                <ArrowRightIcon />
              </Button>
              <Button to={ROUTES.profile} variant="secondary" size="lg">
                Build Your Profile
              </Button>
            </div>
            <p className="mt-6 text-xs uppercase tracking-[0.2em] text-charcoal-muted">
              Powered by The Closest Yes · Designed for every body &amp; budget
            </p>
          </div>

          {/* Local editorial visual composition (no external image URL dependency) */}
          <div className="lg:col-span-5">
            <div className="relative overflow-hidden rounded-3xl border border-sand bg-surface p-6 sm:p-8">
              <div className="aspect-[4/5] w-full overflow-hidden rounded-2xl border border-sand/70 bg-ivory relative flex flex-col justify-between p-6 sm:p-8">
                <div className="flex items-center justify-between text-[10px] uppercase tracking-[0.22em] text-charcoal-muted">
                  <span>Issue 01</span>
                  <span>Inclusive Edit</span>
                </div>

                {/* Minimal architectural garment silhouette SVG */}
                <svg
                  viewBox="0 0 240 280"
                  role="img"
                  aria-label="Minimal editorial garment silhouette placeholder artwork"
                  className="mx-auto my-2 h-auto w-full max-w-[230px]"
                >
                  <rect
                    x="16"
                    y="16"
                    width="208"
                    height="248"
                    rx="104"
                    fill="#ECE7DC"
                  />
                  <path
                    d="M92 78 C98 92 142 92 148 78 L184 96 L198 134 L168 144 L162 122 L166 236 L74 236 L78 122 L72 144 L42 134 L56 96 Z"
                    fill="#344B39"
                  />
                  <path
                    d="M120 88 L120 236"
                    stroke="#F9F7F2"
                    strokeWidth="1.5"
                    strokeDasharray="4 4"
                    opacity="0.7"
                  />
                  <circle cx="120" cy="116" r="3" fill="#D9D0C1" />
                  <circle cx="120" cy="144" r="3" fill="#D9D0C1" />
                  <circle cx="120" cy="172" r="3" fill="#D9D0C1" />
                </svg>

                <div className="border-t border-sand/80 pt-4 flex items-end justify-between gap-4">
                  <div>
                    <p className="font-serif text-lg text-charcoal leading-snug">
                      The Closest Yes
                    </p>
                    <p className="mt-0.5 text-xs text-charcoal-muted">
                      Fit · Dressability · Budget · Style
                    </p>
                  </div>
                  <span className="text-[10px] uppercase tracking-[0.2em] text-forest font-medium shrink-0">
                    Placeholder
                  </span>
                </div>
              </div>
            </div>
          </div>
        </div>
      </section>

      {/* 4. AI Discovery Section — Garment Inspiration Uploads */}
      <section className="border-y border-sand/80 bg-surface">
        <div className="mx-auto max-w-7xl px-5 py-16 sm:px-8 sm:py-24 lg:px-10">
          <div className="grid grid-cols-1 items-center gap-12 lg:grid-cols-12">
            <div className="lg:col-span-6">
              <p className="text-xs font-medium uppercase tracking-[0.2em] text-forest">
                AI Fashion Discovery
              </p>
              <h2 className="mt-3 font-serif text-3xl sm:text-4xl font-normal tracking-tight text-charcoal leading-[1.15]">
                Start with a garment that inspires you.
              </h2>
              <p className="mt-4 text-base text-charcoal-muted leading-relaxed">
                Soon, you&apos;ll be able to upload a reference garment photo
                alongside your measurements, dressing accessibility needs, and
                budget. VEYRA will evaluate every channel — retail, resale,
                rental, and adaptation — to surface the most wearable matches.
              </p>
              <div className="mt-8 flex flex-wrap gap-3">
                <Button to={ROUTES.discover}>
                  Preview Discovery Studio
                  <ArrowRightIcon />
                </Button>
                <Button to={ROUTES.tryOn} variant="secondary">
                  Virtual Try-On Space
                </Button>
              </div>
            </div>

            <div className="lg:col-span-6">
              <Card
                padding="lg"
                className="border-dashed border-sand bg-ivory/70 text-center"
              >
                <div className="mx-auto flex h-14 w-14 items-center justify-center rounded-full border border-sand bg-surface text-forest">
                  <UploadIcon className="h-6 w-6" />
                </div>
                <div className="mt-5 flex justify-center">
                  <Badge tone="neutral">Upload Preview · Coming Soon</Badge>
                </div>
                <h3 className="mt-4 font-serif text-2xl font-normal text-charcoal">
                  Garment Inspiration Upload
                </h3>
                <p className="mx-auto mt-2.5 max-w-md text-sm text-charcoal-muted leading-relaxed">
                  Drop a reference photo to analyze silhouette, neckline,
                  fastening details, and fabric cues. Vision AI integration will
                  be connected in a later task.
                </p>
                <div className="mt-6 grid grid-cols-3 gap-3 text-left text-xs">
                  <div className="rounded-xl border border-sand/80 bg-surface p-3">
                    <p className="font-medium text-charcoal">01 · Reference</p>
                    <p className="mt-1 text-charcoal-muted">Upload look</p>
                  </div>
                  <div className="rounded-xl border border-sand/80 bg-surface p-3">
                    <p className="font-medium text-charcoal">02 · Evaluate</p>
                    <p className="mt-1 text-charcoal-muted">Fit &amp; ease</p>
                  </div>
                  <div className="rounded-xl border border-sand/80 bg-surface p-3">
                    <p className="font-medium text-charcoal">03 · Match</p>
                    <p className="mt-1 text-charcoal-muted">4 channels</p>
                  </div>
                </div>
              </Card>
            </div>
          </div>
        </div>
      </section>

      {/* 5. Four Navigation Cards — Retail, Resale, Rental, Adaptation */}
      <section className="mx-auto max-w-7xl px-5 py-16 sm:px-8 sm:py-24 lg:px-10">
        <div className="max-w-2xl">
          <p className="text-xs font-medium uppercase tracking-[0.2em] text-forest">
            Four Pathways, One Platform
          </p>
          <h2 className="mt-3 font-serif text-3xl sm:text-4xl font-normal tracking-tight text-charcoal leading-[1.15]">
            Choose how a garment enters your wardrobe.
          </h2>
          <p className="mt-4 text-base text-charcoal-muted leading-relaxed">
            Every recommendation balances comfort, sustainability, and budget
            across four connected fashion pathways.
          </p>
        </div>

        <div className="mt-10 grid grid-cols-1 gap-6 sm:grid-cols-2 lg:grid-cols-4">
          {CIRCULAR_CHANNELS.map((channel) => (
            <Link
              key={channel.title}
              to={channel.to}
              className="group block h-full rounded-2xl focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-forest"
            >
              <Card
                interactive
                className="flex h-full flex-col justify-between"
              >
                <div>
                  <div className="flex items-center justify-between text-xs uppercase tracking-[0.18em]">
                    <span className="text-forest font-medium">
                      {channel.eyebrow}
                    </span>
                    <span className="text-charcoal-muted">{channel.index}</span>
                  </div>
                  <h3 className="mt-5 font-serif text-2xl font-normal text-charcoal group-hover:text-forest transition-colors">
                    {channel.title}
                  </h3>
                  <p className="mt-3 text-sm text-charcoal-muted leading-relaxed">
                    {channel.description}
                  </p>
                </div>

                <div className="mt-8 flex items-center gap-2 text-sm font-medium text-forest">
                  <span>{channel.cta}</span>
                  <ArrowRightIcon className="h-4 w-4 transition-transform duration-150 group-hover:translate-x-1" />
                </div>
              </Card>
            </Link>
          ))}
        </div>
      </section>

      {/* 6. Inclusive Sizing & Dressing Accessibility Section */}
      <section className="mx-auto max-w-7xl px-5 pb-4 sm:px-8 lg:px-10">
        <div className="rounded-3xl bg-forest px-6 py-14 text-ivory sm:px-12 sm:py-16 lg:px-16">
          <div className="max-w-2xl">
            <div className="inline-flex items-center gap-2 text-xs font-medium uppercase tracking-[0.2em] text-sand">
              <SparkIcon className="h-4 w-4" />
              <span>Inclusive by Architecture</span>
            </div>
            <h2 className="mt-4 font-serif text-3xl sm:text-4xl font-normal tracking-tight text-ivory leading-[1.15]">
              Inclusive sizing and dressing accessibility belong at the center.
            </h2>
            <p className="mt-4 text-base text-ivory/85 leading-relaxed">
              Clothing should adapt to people — never the other way around.
              VEYRA is structured so fit measurements, mobility needs, sensory
              preferences, and realistic budgets are treated as core design
              inputs, not afterthoughts.
            </p>
          </div>

          <div className="mt-12 grid grid-cols-1 gap-6 md:grid-cols-3">
            {INCLUSIVITY_PILLARS.map((pillar) => (
              <div
                key={pillar.title}
                className="rounded-2xl border border-ivory/20 bg-ivory/5 p-6"
              >
                <h3 className="font-serif text-xl font-normal text-ivory">
                  {pillar.title}
                </h3>
                <p className="mt-3 text-sm text-ivory/80 leading-relaxed">
                  {pillar.description}
                </p>
              </div>
            ))}
          </div>

          <div className="mt-10 flex flex-wrap gap-3">
            <Button to={ROUTES.profile} variant="outlineDark">
              Preview Accessibility Profile
            </Button>
            <Button
              to={ROUTES.adapt}
              variant="ghost"
              className="text-ivory hover:bg-ivory/10 hover:text-ivory"
            >
              View Adaptation Ideas
              <ArrowRightIcon />
            </Button>
          </div>
        </div>
      </section>
    </div>
  );
}
