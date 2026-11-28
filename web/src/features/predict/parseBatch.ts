import type { AgeGroup, Sex } from "@/api/types";
import { AGE_GROUPS } from "@/lib/constants";

export const MAX_ROWS = 200;
export const FIRST = { year: 2005, month: 4 };
export const LAST = { year: 2026, month: 9 };

export interface BatchInput { line: number; raw: string; sex: Sex; age: AgeGroup; year: number; month: number }
export interface BatchProblem { line: number; raw: string; reason: string }

const SEX_WORDS: Record<string, Sex> = { male: "Male", m: "Male", men: "Male", man: "Male", female: "Female", f: "Female", women: "Female", woman: "Female" };

export function inRange(year: number, month: number) {
  const key = year * 12 + month;
  return key >= FIRST.year * 12 + FIRST.month && key <= LAST.year * 12 + LAST.month;
}

function parseAge(token: string): AgeGroup | null {
  const t = token.replace(/[–—]/g, "-").replace(/\s+/g, "");
  if ((AGE_GROUPS as string[]).includes(t)) return t as AgeGroup;
  if (/^65(\+|plus)?$/i.test(t)) return "65+";
  return null;
}

export function parseBatch(text: string): { rows: BatchInput[]; problems: BatchProblem[] } {
  const rows: BatchInput[] = [];
  const problems: BatchProblem[] = [];
  const lines = text.split(/\r?\n/);
  lines.forEach((rawLine, i) => {
    const raw = rawLine.trim();
    const line = i + 1;
    if (!raw || raw.startsWith("#")) return;
    const tokens = raw.split(/[,\t;]+|\s+/).map((t) => t.trim()).filter(Boolean);
    if (i === 0 && /sex/i.test(tokens[0] ?? "")) return;

    if (tokens.length < 3) {
      problems.push({ line, raw, reason: "Needs sex, age group and a date" });
      return;
    }
    const sex = SEX_WORDS[tokens[0].toLowerCase()];
    if (!sex) {
      problems.push({ line, raw, reason: `"${tokens[0]}" is not Male or Female` });
      return;
    }
    const age = parseAge(tokens[1]);
    if (!age) {
      problems.push({ line, raw, reason: `"${tokens[1]}" is not one of ${AGE_GROUPS.join(", ")}` });
      return;
    }
    let year: number;
    let month: number;
    const dated = tokens[2].match(/^(\d{4})[-/](\d{1,2})$/);
    if (dated) {
      year = Number(dated[1]);
      month = Number(dated[2]);
    } else {
      year = Number(tokens[2]);
      month = Number(tokens[3]);
    }
    if (!Number.isInteger(year) || !Number.isInteger(month) || month < 1 || month > 12) {
      problems.push({ line, raw, reason: "Date must be YYYY-MM, or a year and a month 1 to 12" });
      return;
    }
    if (!inRange(year, month)) {
      problems.push({ line, raw, reason: "Date must be between April 2005 and September 2026" });
      return;
    }
    if (rows.length >= MAX_ROWS) {
      problems.push({ line, raw, reason: `Only the first ${MAX_ROWS} rows are predicted` });
      return;
    }
    rows.push({ line, raw, sex, age, year, month });
  });
  return { rows, problems };
}
