import { useMemo } from "react";
import { useStage } from "@/state/stage";

export function Scrubber() {
  const { rounds, index, setIndex, playing, togglePlay, testStartIndex, round } = useStage();
  const last = rounds.length - 1;
  const pct = (i: number) => `${((i + 0.5) / rounds.length) * 100}%`;

  const eras = useMemo(() => {
    const out: { era: string; start: number; end: number }[] = [];
    rounds.forEach((r, i) => {
      const tail = out[out.length - 1];
      if (tail && tail.era === r.era) tail.end = i;
      else out.push({ era: r.era, start: i, end: i });
    });
    return out;
  }, [rounds]);

  const covid = useMemo(() => {
    const ids = rounds.map((r, i) => (r.covid_phase === "COVID shock" ? i : -1)).filter((i) => i >= 0);
    return ids.length ? { start: ids[0], end: ids[ids.length - 1] } : null;
  }, [rounds]);

  const yearMarks = useMemo(() => {
    const seen = new Set<number>();
    return rounds.map((r, i) => ({ r, i })).filter(({ r }) => r.year % 5 === 0 && !seen.has(r.year) && !!seen.add(r.year));
  }, [rounds]);

  return (
    <div className="flex items-start gap-4 max-sm:flex-col max-sm:items-stretch">
      <button
        type="button" onClick={togglePlay}
        aria-label={playing ? "Pause the time lapse" : "Play the time lapse from 2005"}
        className="btn btn-primary h-12 w-12 shrink-0 p-0"
      >
        {playing ? (
          <svg width="14" height="14" viewBox="0 0 16 16" aria-hidden><rect x="3" y="2" width="3.6" height="12" rx="1" fill="currentColor" /><rect x="9.4" y="2" width="3.6" height="12" rx="1" fill="currentColor" /></svg>
        ) : (
          <svg width="14" height="14" viewBox="0 0 16 16" aria-hidden><path d="M4.5 2.2 L13.5 8 L4.5 13.8 Z" fill="currentColor" /></svg>
        )}
      </button>

      <div className="relative min-w-0 flex-1">
        <div className="relative h-12 rounded-xl focus-within:outline-2 focus-within:outline-offset-4 focus-within:outline-ink">
          {covid && <div className="absolute inset-y-0 rounded-md bg-ink/[0.07]" style={{ left: `${(covid.start / rounds.length) * 100}%`, width: `${((covid.end - covid.start + 1) / rounds.length) * 100}%` }} />}
          <div className="absolute left-0 right-0 top-0 h-full rounded-md bg-ink/[0.04]" style={{ left: `${(testStartIndex / rounds.length) * 100}%` }} />
          <div className="absolute inset-0 flex items-center" aria-hidden>
            {rounds.map((r, i) => (
              <div key={r.round_id} className="min-w-0 flex-1" style={{ marginInline: "0.4px" }}>
                <div
                  className="mx-auto w-full rounded-full transition-[height,background-color] duration-200"
                  style={{ height: i === index ? 40 : i <= index ? 20 : 12, background: i === index ? "var(--ink)" : i < index ? "color-mix(in oklab, var(--ink) 55%, transparent)" : "color-mix(in oklab, var(--ink) 18%, transparent)" }}
                />
              </div>
            ))}
          </div>
          <input
            type="range" min={0} max={last} step={1} value={index}
            onChange={(e) => setIndex(Number(e.target.value))}
            aria-label="Survey round"
            aria-valuetext={`${round.date.slice(0, 7)}`}
            className="scrub-input absolute inset-0"
          />
        </div>

        <div className="relative mt-2 h-4 text-[0.75rem] text-ink-3" aria-hidden>
          {yearMarks.map(({ r, i }) => (
            <span key={r.year} className="tabular absolute -translate-x-1/2" style={{ left: pct(i) }}>{r.year}</span>
          ))}
        </div>

        <div className="relative mt-3 hidden h-5 text-[0.72rem] text-ink-3 sm:block" aria-hidden>
          {eras.map((e) => (
            <span key={e.era} className="absolute flex items-center gap-1.5 border-l border-line pl-2" style={{ left: `${(e.start / rounds.length) * 100}%` }}>Method {e.era}</span>
          ))}
        </div>

        <div className="mt-3 flex flex-wrap items-center gap-x-5 gap-y-1 text-[0.78rem] text-ink-3">
          <span className="flex items-center gap-1.5"><span className="h-2.5 w-4 rounded-sm bg-ink/10" />COVID shock</span>
          <span className="flex items-center gap-1.5"><span className="h-2.5 w-4 rounded-sm bg-ink/[0.05] ring-1 ring-line" />Test period</span>
          <button type="button" onClick={() => setIndex(testStartIndex)} className="font-medium text-ink-2 underline decoration-line underline-offset-4 hover:text-ink">Jump to the test period</button>
          <span className="text-ink-3 max-sm:hidden">Arrow keys step one survey at a time.</span>
        </div>
      </div>
    </div>
  );
}
