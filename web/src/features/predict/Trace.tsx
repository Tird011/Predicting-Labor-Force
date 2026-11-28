import type { ReactNode } from "react";
import { motion, useReducedMotion } from "motion/react";
import type { Explanation } from "@/api/types";
import { ageLabel, monthYear } from "@/lib/constants";
import { sexColor, usePalette } from "@/lib/palette";
import { EncodingBars } from "./EncodingBars";
import { TreeSwarm } from "./TreeSwarm";

function Step({ n, title, note, delay, children }: { n: number; title: string; note?: string; delay: number; children: ReactNode }) {
  const reduce = useReducedMotion();
  return (
    <motion.li
      initial={reduce ? false : { opacity: 0, y: 10 }} animate={{ opacity: 1, y: 0 }}
      transition={{ delay, duration: 0.5, ease: [0.16, 1, 0.3, 1] }}
      className="grid grid-cols-[2rem_minmax(0,1fr)] gap-x-4 pb-9 last:pb-0"
    >
      <div className="flex flex-col items-center">
        <span className="tabular grid h-8 w-8 place-items-center rounded-full border border-line bg-elevated text-sm font-semibold">{n}</span>
        <span className="mt-2 w-px flex-1 bg-line" aria-hidden />
      </div>
      <div className="min-w-0 pt-1">
        <h4 className="text-[1.02rem] font-semibold">{title}</h4>
        {note && <p className="mt-1 max-w-[62ch] text-sm text-ink-3">{note}</p>}
        <div className="mt-4">{children}</div>
      </div>
    </motion.li>
  );
}

export function Trace({ data }: { data: Explanation }) {
  const palette = usePalette();
  const { sex, age_group, year, month } = data.input;
  const color = sexColor(palette, sex);
  return (
    <ol className="list-none" aria-label="How the model reached this prediction">
      <Step n={1} title="Your input" delay={0}>
        <div className="flex flex-wrap gap-2">
          {[sex === "Male" ? "Men" : "Women", `Age ${ageLabel(age_group)}`, monthYear(year, month)].map((t) => (
            <span key={t} className="rounded-full border border-line bg-well px-3.5 py-1.5 text-sm">{t}</span>
          ))}
        </div>
      </Step>
      <Step n={2} title="Features derived from it" note="Method era and COVID phase come from the date, because the PSA changed its survey method in 2016 and 2021." delay={0.25}>
        <dl className="tabular grid grid-cols-2 gap-x-6 text-[0.84rem] sm:grid-cols-3">
          {Object.entries(data.features).map(([k, v]) => (
            <div key={k} className="flex justify-between gap-3 border-b border-line py-1.5"><dt className="text-ink-3">{k}</dt><dd>{String(v)}</dd></div>
          ))}
        </dl>
      </Step>
      <Step n={3} title="Encoded into 19 numbers" note="Categories become on/off switches. Numbers are rescaled around the training average." delay={0.5}>
        <EncodingBars encoding={data.encoding} />
      </Step>
      {data.trees && (
        <Step n={4} title={`${data.trees.count} trees vote`} note={`The trees agree within ${data.trees.std.toFixed(2)} points. Agreement is not accuracy: on unseen rounds the model's typical miss is ${data.model.test_metrics.RMSE.toFixed(1)} points.`} delay={0.75}>
          <TreeSwarm trees={data.trees} prediction={data.prediction} actual={data.actual} lookup={data.lookup.value} color={color} delay={0.85} />
        </Step>
      )}
      <Step n={data.trees ? 5 : 4} title="The votes are averaged" delay={1.2}>
        <p className="text-sm text-ink-2">
          <span className="tabular text-ink">{data.prediction.toFixed(1)}%</span>, with a likely range of {data.band.low.toFixed(1)} to {data.band.high.toFixed(1)} ({data.band.basis}).
        </p>
      </Step>
    </ol>
  );
}
