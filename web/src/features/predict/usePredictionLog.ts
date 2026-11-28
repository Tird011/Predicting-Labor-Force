import { useCallback, useEffect, useState } from "react";
import type { AgeGroup, Sex } from "@/api/types";

export interface LogEntry {
  id: string;
  at: string;
  sex: Sex;
  age: AgeGroup;
  year: number;
  month: number;
  prediction: number;
  low: number;
  high: number;
  actual: number | null;
  lookup: number | null;
}

const KEY = "trabaho.log";
const LIMIT = 100;

function read(): LogEntry[] {
  try {
    const raw = localStorage.getItem(KEY);
    const parsed = raw ? JSON.parse(raw) : [];
    return Array.isArray(parsed) ? parsed : [];
  } catch {
    return [];
  }
}

export function usePredictionLog() {
  const [entries, setEntries] = useState<LogEntry[]>(read);

  useEffect(() => {
    try {
      localStorage.setItem(KEY, JSON.stringify(entries));
    } catch {
      /* storage unavailable: keep the log in memory */
    }
  }, [entries]);

  const add = useCallback((items: Omit<LogEntry, "id" | "at">[]) => {
    const at = new Date().toISOString();
    setEntries((prev) => [...items.map((e, i) => ({ ...e, at, id: `${Date.now()}-${i}-${Math.random().toString(36).slice(2, 7)}` })), ...prev].slice(0, LIMIT));
  }, []);

  const clear = useCallback(() => setEntries([]), []);
  return { entries, add, clear };
}

export function toCsv(entries: LogEntry[]) {
  const head = "time,sex,age_group,year,month,prediction,low,high,psa_actual,last_3_rounds";
  const body = entries.map((e) => [e.at, e.sex, e.age, e.year, e.month, e.prediction, e.low, e.high, e.actual ?? "", e.lookup ?? ""].join(","));
  return [head, ...body].join("\n");
}

export function download(name: string, text: string, type = "text/csv") {
  const url = URL.createObjectURL(new Blob([text], { type }));
  const a = document.createElement("a");
  a.href = url;
  a.download = name;
  a.click();
  URL.revokeObjectURL(url);
}
