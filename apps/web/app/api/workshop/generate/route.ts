import { runWorkshopCliRoute } from "@/lib/workshop-clean-api";

export const runtime = "nodejs";
export const maxDuration = 120;

export async function POST(request: Request) {
  return runWorkshopCliRoute(request, "workshop_generate_cli.py", "generate", {
    includeGenerateArgs: true,
  });
}
