import { motion, useReducedMotion } from "motion/react";
import { MONTHS, ageLabel } from "@/lib/constants";
import { sexColor, usePalette } from "@/lib/palette";
import { useStage } from "@/state/stage";
import { Stat } from "@/components/ui";
import { PatternChart } from "@/features/stage/PatternChart";
import { Scrubber } from "@/features/stage/Scrubber";

const sign = (n: number) => `${n >= 0 ? "+" : "−"}${Math.abs(n).toFixed(1)} pts`;

export function Hero() {
  const reduce = useReducedMotion();
  const palette = usePalette();
  const { round, selected, index, testStartIndex, togglePlay, playing } = useStage();
  const cell = round.cells.find((c) => c.sex === selected.sex && c.age_group === selected.age)!;
  const inTest = index >= testStartIndex;

  const play = () => {
    if (!playing) document.getElementById("pattern")?.scrollIntoView({ behavior: reduce ? "auto" : "smooth", block: "start" });
    togglePlay();
  };

  return (
    <section aria-labelledby="hero-title" className="relative">
      <div className="mx-auto flex min-h-[74vh] max-w-[1180px] flex-col items-center justify-center px-5 pb-10 pt-36 text-center sm:px-8">
        <h1 id="hero-title" className="display hero-title text-[clamp(2.9rem,8.4vw,7.2rem)]">
          Who is in the<br />labor force?
        </h1>
        <motion.p
          initial={reduce ? false : { opacity: 0, y: 10 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: 0.7, duration: 0.8, ease: [0.16, 1, 0.3, 1] }}
          className="mt-6 max-w-[46ch] text-lg text-ink-2 sm:text-[1.3rem] sm:leading-[1.45]"
        >
          A random forest trained on 21 years of Philippine Labor Force Surveys forecasts how many men and women of each age are working or looking for work, side by side with the average of the last three rounds.
        </motion.p>
        <motion.div
          initial={reduce ? false : { opacity: 0, y: 10 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: 0.9, duration: 0.8, ease: [0.16, 1, 0.3, 1] }}
          className="mt-9 flex flex-wrap justify-center gap-3"
        >
          <a href="#predict-title" className="btn btn-primary">Make a prediction</a>
          <button type="button" onClick={play} className="btn btn-quiet glass">
            <svg width="12" height="12" viewBox="0 0 16 16" aria-hidden><path d="M4 2.2 L13.5 8 L4 13.8 Z" fill="currentColor" /></svg>
            Play 2005 to 2026
          </button>
        </motion.div>
      </div>

      <motion.div
        id="pattern"
        initial={reduce ? false : { opacity: 0, y: 40, scale: 0.98 }} animate={{ opacity: 1, y: 0, scale: 1 }} transition={{ delay: 1.0, duration: 1.1, ease: [0.16, 1, 0.3, 1] }}
        className="glass mx-auto max-w-[1180px] scroll-mt-24 rounded-[var(--radius-card)] p-5 sm:mx-8 sm:p-8 xl:mx-auto"
      >
        <div className="mb-6 flex flex-wrap items-end justify-between gap-x-10 gap-y-5">
          <div aria-live="polite">
            <div className="text-[clamp(2rem,3.6vw,3rem)] font-semibold leading-none tracking-tight" style={{ fontStretch: "118%" }}>
              {MONTHS[round.month - 1]} {round.year}
            </div>
            <div className="mt-2.5 flex flex-wrap items-center gap-2 text-sm text-ink-3">
              <span>Survey method {round.era}</span>
              {round.covid_phase !== "Pre-COVID" && <span className="rounded-full border border-line px-2.5 py-0.5">{round.covid_phase}</span>}
              <span className={`rounded-full px-2.5 py-0.5 ${inTest ? "bg-ink text-bg" : "border border-line"}`}>{inTest ? "Test period" : "Training period"}</span>
            </div>
          </div>
          <dl className="grid grid-cols-3 gap-x-8">
            <div className="col-span-3 mb-2 flex items-center gap-2 text-[0.8rem] text-ink-2">
              <span className="h-2 w-2 rounded-full" style={{ background: sexColor(palette, selected.sex) }} />
              {selected.sex === "Male" ? "Men" : "Women"} {ageLabel(selected.age)}
            </div>
            <Stat label="Model" value={`${cell.prediction.toFixed(1)}%`} note={sign(cell.prediction - cell.actual)} />
            <Stat label="PSA survey" value={`${cell.actual.toFixed(1)}%`} note="Actual" />
            <Stat label="Last 3 rounds" value={cell.lookup === null ? "–" : `${cell.lookup.toFixed(1)}%`} note={cell.lookup === null ? "No history" : sign(cell.lookup - cell.actual)} />
          </dl>
        </div>
        <PatternChart />
        <div className="mt-6 border-t border-line pt-5"><Scrubber /></div>
      </motion.div>
    </section>
  );
}
