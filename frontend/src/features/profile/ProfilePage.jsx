import { Button, Card, EmptyState, PageHeader } from "../../components/ui";
import { ROUTES } from "../../config/navigation";

const PROFILE_SECTIONS = [
  {
    title: "Body Measurements",
    description:
      "Placeholder for chest, waist, hip, shoulder, torso, and inseam preferences to replace unreliable standard size labels.",
  },
  {
    title: "Dressing Accessibility",
    description:
      "Placeholder for closure preferences (magnetic, side-zip, pull-on), mobility needs, seated fit, and sensory requirements.",
  },
  {
    title: "Budget & Preferences",
    description:
      "Placeholder for spending ranges across buying new, resale, rental, and tailoring adaptations.",
  },
];

export default function ProfilePage() {
  return (
    <div className="mx-auto max-w-7xl px-5 py-12 sm:px-8 sm:py-16 lg:px-10">
      <PageHeader
        eyebrow="Personal Fashion Profile"
        title="Fit, comfort, and accessibility preferences."
        description="Define the criteria VEYRA uses to evaluate garments. Authentication and persistent profile storage are intentionally excluded from Task T2."
        statusLabel="Placeholder · No Auth Yet"
        actions={
          <Button to={ROUTES.discover} variant="secondary">
            Preview Discovery
          </Button>
        }
      />

      <div className="grid grid-cols-1 gap-6 md:grid-cols-3">
        {PROFILE_SECTIONS.map((section) => (
          <Card key={section.title}>
            <p className="text-[11px] font-medium uppercase tracking-[0.2em] text-forest">
              Planned Section
            </p>
            <h2 className="mt-3 font-serif text-xl font-normal text-charcoal">
              {section.title}
            </h2>
            <p className="mt-2.5 text-sm text-charcoal-muted leading-relaxed">
              {section.description}
            </p>
          </Card>
        ))}
      </div>

      <div className="mt-8">
        <EmptyState
          badge="Module: features/profile"
          title="Interactive profile forms coming in a later task"
          description="No personal data is collected or saved in this build. Form schemas and local/backend persistence will be implemented cleanly inside this feature module."
          action={<Button to={ROUTES.home}>Return Home</Button>}
        />
      </div>
    </div>
  );
}
