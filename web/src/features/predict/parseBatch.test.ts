import { describe, expect, it } from "vitest";
import { inRange, parseBatch } from "./parseBatch";

describe("parseBatch", () => {
  it("reads comma, tab and space separated rows and skips a header", () => {
    const { rows, problems } = parseBatch("sex,age_group,date\nFemale,35-44,2025-07\nM\t65+\t2010\t2\nwomen 15–24 2026-09");
    expect(problems).toEqual([]);
    expect(rows.map((r) => [r.sex, r.age, r.year, r.month])).toEqual([
      ["Female", "35-44", 2025, 7],
      ["Male", "65+", 2010, 2],
      ["Female", "15-24", 2026, 9],
    ]);
  });

  it("explains each rejected row", () => {
    const { rows, problems } = parseBatch("Other,35-44,2025-07\nFemale,10-14,2025-07\nFemale,35-44,2026-12\nFemale,35-44,2025-13\nFemale");
    expect(rows).toHaveLength(0);
    expect(problems.map((p) => p.line)).toEqual([1, 2, 3, 4, 5]);
    expect(problems[2].reason).toContain("April 2005");
  });

  it("ignores blank lines and comments", () => {
    expect(parseBatch("\n# test\n\nMale,25-34,2020-04\n").rows).toHaveLength(1);
  });

  it("checks the date range at both ends", () => {
    expect(inRange(2005, 3)).toBe(false);
    expect(inRange(2005, 4)).toBe(true);
    expect(inRange(2026, 9)).toBe(true);
    expect(inRange(2026, 10)).toBe(false);
  });
});
