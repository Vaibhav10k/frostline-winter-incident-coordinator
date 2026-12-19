// MOCK ONLY. Imitates what the backend does (AI extraction + deterministic priority engine) so the
// mock service can answer POST /incidents. The real frontend never scores priority itself.
import type { Category, PriorityLevel, Severity } from "../types";

interface Rule {
  category: Category;
  terms: RegExp[];
  base: number;
  phrase: string;
}

const RULES: Rule[] = [
  { category: "ICE", terms: [/\bice\b/, /\bicy\b/, /slip/, /frost/, /frozen/], base: 55, phrase: "ice hazard" },
  { category: "SNOW", terms: [/snow/, /plow/, /shovel/, /accumulation/, /snowdrift/], base: 52, phrase: "snow accumulation" },
  { category: "HEATING", terms: [/heat/, /radiator/, /boiler/, /furnace/, /cold building/, /no heat/, /temperature/], base: 60, phrase: "heating failure" },
  { category: "POWER", terms: [/power/, /outage/, /electric/, /blackout/, /lights/, /generator/, /circuit/], base: 68, phrase: "power outage" },
  { category: "ACCESSIBILITY", terms: [/wheelchair|ramp|accessible|accessibility|mobility|ada|pathway/, /blocked.*ramp/, /emergency exit/], base: 55, phrase: "accessibility barrier" },
];
const OTHER: Rule = { category: "OTHER", terms: [], base: 25, phrase: "winter issue" };

const MODIFIERS: { test: RegExp; points: number; reason: string; severe: boolean }[] = [
  { test: /fell|\bfall|injur|hurt|slipped/, points: 20, reason: "Injury reported or likely", severe: true },
  { test: /electrical|flooding/, points: 12, reason: "Active flooding or water near electrical equipment", severe: true },
  { test: /wheelchair|emergency exit|blocked|cannot get in/, points: 14, reason: "Blocks access or an emergency route", severe: false },
  { test: /whole|entire|everyone/, points: 8, reason: "Affects a large area or many people", severe: false },
  { test: /since|hours|last night|over \d+ minutes/, points: 6, reason: "Ongoing for an extended period", severe: false },
];

export function levelForScore(score: number): PriorityLevel {
  if (score >= 80) return "CRITICAL";
  if (score >= 60) return "HIGH";
  if (score >= 30) return "MEDIUM";
  return "LOW";
}

const cap = (text: string) => text.charAt(0).toUpperCase() + text.slice(1);

export function mockExtract(description: string, location: string, _room: string | null) {
  const lower = description.toLowerCase();
  let best = OTHER;
  let hits = 0;
  for (const rule of RULES) {
    const count = rule.terms.filter((term) => term.test(lower)).length;
    if (count > hits) {
      best = rule;
      hits = count;
    }
  }

  const matched = MODIFIERS.filter((m) => m.test.test(lower));
  const severity: Severity = matched.some((m) => m.severe)
    ? "CRITICAL"
    : matched.length > 0
      ? "HIGH"
      : best === OTHER
        ? "LOW"
        : "MEDIUM";
  const priority_score = Math.min(98, best.base + matched.reduce((sum, m) => sum + m.points, 0));

  return {
    title: [location, best.phrase].filter(Boolean).join(" "),
    category: best.category,
    severity,
    priority_score,
    priority: levelForScore(priority_score),
    priority_reasons: [`${cap(severity)} reported severity`, ...matched.map((m) => m.reason)],
    ai_extraction: {
      provider: "mock",
      confidence: best === OTHER ? 0.48 : Math.min(0.96, 0.66 + hits * 0.08),
    },
  };
}