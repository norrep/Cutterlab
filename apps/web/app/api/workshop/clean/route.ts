import { runWorkshopCliRoute } from "@/lib/workshop-clean-api";

export const runtime = "nodejs";
export const maxDuration = 120;

/** Legacy monolith — préférer /contour + /generate. */
export async function POST(request: Request) {
  return runWorkshopCliRoute(request, "workshop_clean_cli.py", "clean", {
    includeGenerateArgs: true,
  });
}
