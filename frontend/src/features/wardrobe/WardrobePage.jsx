import { Button, EmptyState, PageHeader } from "../../components/ui";
import { ROUTES } from "../../config/navigation";

export default function WardrobePage() {
  return (
    <div className="mx-auto max-w-7xl px-5 py-12 sm:px-8 sm:py-16 lg:px-10">
      <PageHeader
        eyebrow="Personal Wardrobe"
        title="Saved garments and outfits in one place."
        description="A dedicated space to organize garments you already own, pieces you're considering, try-on previews, and alteration notes."
        statusLabel="Placeholder · Storage Pending"
        actions={
          <Button to={ROUTES.discover} variant="secondary">
            Discover New Pieces
          </Button>
        }
      />

      <EmptyState
        badge="Module: features/wardrobe"
        title="Your wardrobe workspace is ready"
        description="Saving garments, managing existing items for adaptation, and revisiting virtual try-on results will be connected after database models and APIs are added."
        action={
          <>
            <Button to={ROUTES.shop}>Browse Retail Placeholder</Button>
            <Button to={ROUTES.adapt} variant="secondary">
              Explore Adaptation
            </Button>
          </>
        }
      />
    </div>
  );
}
