import { ArrowRightIcon, Button, PageHeader } from "../components/ui";
import { ROUTES } from "../config/navigation";

export default function NotFoundPage() {
  return (
    <div className="mx-auto max-w-3xl px-5 py-16 sm:px-8 sm:py-24 lg:px-10">
      <PageHeader
        eyebrow="404 · Page Not Found"
        title="This page is not in the collection."
        description="The route you visited doesn't exist or may have moved. Head back to the homepage or jump straight into discovery."
      />
      <div className="flex flex-wrap gap-3">
        <Button to={ROUTES.home}>
          Return Home
          <ArrowRightIcon />
        </Button>
        <Button to={ROUTES.discover} variant="secondary">
          Explore Discover
        </Button>
      </div>
    </div>
  );
}
