import { PageSkeleton } from "@/components/ui/skeleton";

/** Shown at once while the next page of the shop is being prepared, so a click always reacts. */
export default function StoreLoading() {
  return <PageSkeleton />;
}
