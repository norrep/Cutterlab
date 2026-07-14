import { runWorkshopContourRoute } from "@/lib/workshop-clean-api";

export const runtime = "nodejs";
export const maxDuration = 60;

export async function POST(request: Request) {
  return runWorkshopContourRoute(request);
}
