import {
  availableWorkshopTools,
  countAvailableWorkshopTools,
  hasUpcomingWorkshopTools,
  isWorkshopToolSelectable,
  workshopCatalogGroups,
  WORKSHOP_TOOL_DEFINITIONS,
} from "./workshop-tool-catalog";

function assert(condition: boolean, message: string): void {
  if (!condition) throw new Error(message);
}

const groups = workshopCatalogGroups();
assert(groups.length === 3, "three catalog categories");
assert(groups[0]?.category.label === "Découpe", "first category is Découpe");
assert(countAvailableWorkshopTools() === 2, "two available tools today");
assert(availableWorkshopTools().length === 2, "availableWorkshopTools returns workshop display set");
assert(hasUpcomingWorkshopTools(), "upcoming tools kept in internal catalog");

const cutting = groups.find((group) => group.category.id === "cutting");
assert(cutting?.tools.filter((tool) => isWorkshopToolSelectable(tool.status)).length === 2, "two cutting tools available");

const upcoming = WORKSHOP_TOOL_DEFINITIONS.filter((tool) => !isWorkshopToolSelectable(tool.status));
assert(upcoming.length === 4, "four upcoming tools");
assert(upcoming.every((tool) => tool.description.length > 0), "upcoming tools have descriptions");

console.info("workshop-tool-catalog.test.ts OK");
