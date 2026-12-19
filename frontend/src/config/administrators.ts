// The API contract has no endpoint that lists administrators, so the people an incident can be
// assigned to are configured here. `id` is the value sent and received as `assigned_to`.
export interface Administrator {
  id: string;
  name: string;
  team: string;
}

export const ADMINISTRATORS: Administrator[] = [
  { id: "admin_001", name: "Dana Whitfield", team: "Operations desk" },
  { id: "admin_002", name: "Marcus Oyelaran", team: "Grounds & Snow Removal" },
  { id: "admin_003", name: "Priya Raghunathan", team: "Heating & Facilities" },
  { id: "admin_004", name: "Tom Lindqvist", team: "Water & Plumbing" },
  { id: "admin_005", name: "Jorge Castellanos", team: "Electrical" },
];

export function administratorName(id: string | null | undefined): string {
  if (!id) return "Unassigned";
  return ADMINISTRATORS.find((a) => a.id === id)?.name ?? id;
}
