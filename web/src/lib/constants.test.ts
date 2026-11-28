import { describe, expect, it } from "vitest";
import { AGE_GROUPS, SEXES, ageLabel, cellIndex, monthYear, shortMonthYear } from "./constants";

describe("constants", () => {
  it("indexes the 12 groups without gaps or repeats", () => {
    const seen = new Set<number>();
    for (const sex of SEXES) for (const age of AGE_GROUPS) seen.add(cellIndex(sex, age));
    expect(seen.size).toBe(12);
    expect(Math.min(...seen)).toBe(0);
    expect(Math.max(...seen)).toBe(11);
  });

  it("puts men first and women second, matching the chart packing", () => {
    expect(cellIndex("Male", "15-24")).toBe(0);
    expect(cellIndex("Female", "15-24")).toBe(6);
    expect(cellIndex("Female", "65+")).toBe(11);
  });

  it("formats labels", () => {
    expect(ageLabel("35-44")).toBe("35–44");
    expect(ageLabel("65+")).toBe("65+");
    expect(monthYear(2025, 7)).toBe("July 2025");
    expect(shortMonthYear(2005, 4)).toBe("Apr 2005");
  });
});
