// MOCK ONLY. Seed incidents for the mock service. Nothing outside src/services/mock imports this.
import { administratorName } from "@/config/administrators";
import type { HistoryEntry, Incident, Status } from "../types";
import { mockExtract } from "./classifier";

export const MOCK_ADMIN_ID = "admin_001";

interface Seed {
  description: string;
  location: string;
  minutesAgo: number;
  status: Status;
  assignee?: string;
  resolution?: string;
}

const SEEDS: Seed[] = [
  {
    description: "A student slipped and fell on the icy steps outside the main entrance of Hartwell Library this morning. The whole staircase is a sheet of ice and nobody has salted it.",
    location: "Hartwell Library, Main entrance steps",
    minutesAgo: 18,
    status: "SUBMITTED",
  },
  {
    description: "Black ice on the steps at the Hartwell Library front entrance, I almost fell twice. Please salt it.",
    location: "Hartwell Library, Front entrance",
    minutesAgo: 9,
    status: "SUBMITTED",
  },
  {
    description: "No heat in Brennan Residence Hall third floor since last night. Rooms are freezing and radiators are cold in the entire wing.",
    location: "Brennan Residence Hall, 3rd floor, east wing",
    minutesAgo: 300,
    status: "IN_PROGRESS",
    assignee: "admin_003",
  },
  {
    description: "A pipe burst in the basement lab of Aldrin Science Hall. Water is flooding the corridor near room B12 and getting close to the electrical panels.",
    location: "Aldrin Science Hall, Basement, near B12",
    minutesAgo: 75,
    status: "ASSIGNED",
    assignee: "admin_004",
  },
  {
    description: "The wheelchair ramp at the Student Union north door is completely blocked by a snow bank left by the plow. Wheelchair users cannot get in.",
    location: "Student Union, North door ramp",
    minutesAgo: 140,
    status: "UNDER_REVIEW",
  },
  {
    description: "Power is out in Kessler Athletics Center after the storm. Lights are off in the whole building and the pool pumps have stopped.",
    location: "Kessler Athletics Center, Whole building",
    minutesAgo: 220,
    status: "IN_PROGRESS",
    assignee: "admin_005",
  },
  {
    description: "Parking Lot C has not been plowed. Cars are stuck in deep snow near the exit.",
    location: "Parking Lot C, Exit lane",
    minutesAgo: 400,
    status: "ASSIGNED",
    assignee: "admin_002",
  },
  {
    description: "The east gate shuttle has not shown up for over 40 minutes. About a dozen people are waiting outside.",
    location: "East Gate Shuttle Stop, Shelter",
    minutesAgo: 55,
    status: "UNDER_REVIEW",
  },
  {
    description: "Large icicles are hanging over the walkway between the North Quad buildings and could fall on people passing underneath.",
    location: "North Quad, Covered walkway",
    minutesAgo: 35,
    status: "SUBMITTED",
  },
  {
    description: "Heating is not working in Aldrin Science Hall lecture room 204. Students are sitting in coats.",
    location: "Aldrin Science Hall, Room 204",
    minutesAgo: 1500,
    status: "RESOLVED",
    assignee: "admin_003",
    resolution:
      "Replaced the failed zone valve actuator. Room temperature was back to 21°C within two hours.",
  },
  {
    description: "Snow is piled up against the emergency exit behind the Student Union kitchen. The door will not open.",
    location: "Student Union, Kitchen rear exit",
    minutesAgo: 2000,
    status: "RESOLVED",
    assignee: "admin_002",
    resolution:
      "Cleared the snow and added the exit to the daily clearing route. Door tested and opens fully.",
  },
  {
    description: "Radiators are cold on Brennan third floor, no heat at all in our room.",
    location: "Brennan Residence Hall, Room 314",
    minutesAgo: 250,
    status: "UNDER_REVIEW",
  },
  {
    description: "The path between Parking Lot C and the science hall is very slippery and needs grit.",
    location: "Parking Lot C, Footpath to Aldrin",
    minutesAgo: 600,
    status: "ASSIGNED",
    assignee: "admin_002",
  },
  {
    description: "Water is dripping from the ceiling on the second floor of Hartwell Library, maybe a frozen pipe leak above the reading room.",
    location: "Hartwell Library, 2nd floor reading room",
    minutesAgo: 95,
    status: "UNDER_REVIEW",
  },
  {
    description: "Toilets on the ground floor of Brennan Residence Hall are not flushing. The drain line seems frozen and there is a sewage smell since this morning.",
    location: "Brennan Residence Hall, Ground floor washrooms",
    minutesAgo: 180,
    status: "UNDER_REVIEW",
  },
];

const ORDER: Status[] = ["SUBMITTED", "UNDER_REVIEW", "ASSIGNED", "IN_PROGRESS", "RESOLVED", "CLOSED", "REJECTED"];

export function mockIncidentId(n: number): string {
  return `inc_${String(n).padStart(6, "0")}`;
}

export function buildSeedIncidents(now: number): Incident[] {
  return SEEDS.map((seed, index) => {
    const extracted = mockExtract(seed.description, seed.location, null);
    const span = seed.minutesAgo * 60_000;
    const reached = ORDER.slice(0, ORDER.indexOf(seed.status) + 1);
    const assignee = seed.assignee ?? null;

    const history: HistoryEntry[] = reached.map((status, step) => {
      const changed_at = new Date(now - span + (span * 0.8 * step) / ORDER.length).toISOString();
      const notes: Record<Status, [string, string]> = {
        SUBMITTED: ["system", "Report received and analysed."],
        UNDER_REVIEW: [MOCK_ADMIN_ID, "Reviewed and confirmed the details."],
        ASSIGNED: [MOCK_ADMIN_ID, `Assigned to ${administratorName(assignee)}.`],
        IN_PROGRESS: [assignee ?? MOCK_ADMIN_ID, "On site, work started."],
        RESOLVED: [assignee ?? MOCK_ADMIN_ID, seed.resolution ?? "Resolved."],
        CLOSED: [assignee ?? MOCK_ADMIN_ID, "Closed after verification."],
        REJECTED: [MOCK_ADMIN_ID, "Rejected as not a valid incident."],
      };
      const [changed_by, note] = notes[status];
      let fromStatus: Status | null = null;
      if (step > 0 && step - 1 < reached.length) {
        fromStatus = reached[step - 1]!;
      }
      return { id: mockIncidentId(step), incident_id: "", from_status: fromStatus, to_status: status, changed_by, note: note ?? null, changed_at };
    });

    const created_at = new Date(now - span).toISOString();
    const last = history.at(-1)?.changed_at ?? created_at;
    return {
      id: mockIncidentId(index + 1),
      title: extracted.title,
      description: seed.description,
      location: seed.location,
      reported_at: created_at,
      status: seed.status,
      priority: extracted.priority,
      priority_score: extracted.priority_score,
      priority_reasons: extracted.priority_reasons,
      reporter_name: `User ${String(index + 1).padStart(3, "0")}`,
      reporter_contact: null,
      category: extracted.category,
      ai_extracted: true,
      ai_confidence: extracted.ai_extraction.confidence,
      ai_provider: extracted.ai_extraction.provider,
      duplicate_of: null,
      duplicate_group_id: null,
      assigned_to: assignee,
      created_at,
      updated_at: last,
      resolved_at: seed.status === "RESOLVED" ? last : null,
      resolution_note: seed.resolution ?? null,
      history,
      possible_duplicates: [],
    };
  });
}