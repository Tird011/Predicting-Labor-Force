import { createContext, useCallback, useContext, useEffect, useMemo, useState, type ReactNode } from "react";
import type { AgeGroup, PatternRound, Patterns, Sex } from "@/api/types";

export interface Selection { sex: Sex; age: AgeGroup }

interface StageValue {
  patterns: Patterns;
  rounds: PatternRound[];
  index: number;
  round: PatternRound;
  setIndex: (index: number) => void;
  playing: boolean;
  togglePlay: () => void;
  selected: Selection;
  select: (selection: Selection) => void;
  testStartIndex: number;
}

const StageContext = createContext<StageValue | null>(null);
const STEP_MS = 150;

export function StageProvider({ patterns, children }: { patterns: Patterns; children: ReactNode }) {
  const rounds = patterns.rounds;
  const last = rounds.length - 1;
  const [index, setIndexState] = useState(last);
  const [playing, setPlaying] = useState(false);
  const [selected, select] = useState<Selection>({ sex: "Female", age: "35-44" });

  const testStartIndex = useMemo(() => {
    const found = rounds.findIndex((r) => r.date.slice(0, 7) >= patterns.test_start);
    return found < 0 ? last : found;
  }, [rounds, patterns.test_start, last]);

  const setIndex = useCallback((next: number) => setIndexState(Math.max(0, Math.min(last, next))), [last]);

  useEffect(() => {
    if (!playing) return;
    const timer = window.setInterval(() => {
      setIndexState((i) => {
        if (i >= last) {
          setPlaying(false);
          return i;
        }
        return i + 1;
      });
    }, STEP_MS);
    return () => window.clearInterval(timer);
  }, [playing, last]);

  const togglePlay = useCallback(() => {
    if (!playing && index >= last) setIndexState(0);
    setPlaying((p) => !p);
  }, [playing, index, last]);

  const value = useMemo<StageValue>(
    () => ({ patterns, rounds, index, round: rounds[index], setIndex: (n) => { setPlaying(false); setIndex(n); }, playing, togglePlay, selected, select, testStartIndex }),
    [patterns, rounds, index, setIndex, playing, togglePlay, selected, testStartIndex],
  );
  return <StageContext.Provider value={value}>{children}</StageContext.Provider>;
}

export function useStage() {
  const value = useContext(StageContext);
  if (!value) throw new Error("useStage must be used inside StageProvider");
  return value;
}
