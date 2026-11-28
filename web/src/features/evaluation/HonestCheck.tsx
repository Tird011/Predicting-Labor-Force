import { motion, useReducedMotion } from "motion/react";
import { useMeta } from "@/api/queries";
import { BACKTEST, BACKTEST_MEAN, BOOTSTRAP, EVALUATION_SOURCE, TEST_BASELINES } from "@/lib/evaluation";
import { Section } from "@/components/ui";

const ease = [0.16, 1, 0.3, 1] as const;

export function HonestCheck() {
  const reduce = useReducedMotion();
  const meta = useMeta().data;
  const maxTest = TEST_BASELINES[0].mse;
  const maxBack = Math.max(...BACKTEST.flatMap((b) => [b.model, b.lookup]));

  return (
    <Section id="accuracy-title" title="Is it better than a simple average?" intro="Not clearly, and we checked. On held-out months it ties an average of the last three surveys, and across other periods it does a little worse. Its advantage is that it needs no recent surveys at all.">
      <div className="grid gap-6 lg:grid-cols-2">
        <div className="glass rounded-[var(--radius-card)] p-6 sm:p-8">
          <h3 className="text-lg font-semibold">Error on the test period</h3>
          <p className="mt-1 text-sm text-ink-3">Mean squared error, in points squared. Lower is better.</p>
          <ul className="mt-7 space-y-5">
            {TEST_BASELINES.map((b, i) => {
              const model = b.key === "model";
              return (
                <li key={b.key}>
                  <div className="flex items-baseline justify-between gap-4">
                    <span className={model ? "font-semibold" : "text-ink-2"}>{b.label}</span>
                    <span className={`tabular text-lg ${model ? "font-semibold" : "text-ink-2"}`}>{b.mse.toFixed(2)}</span>
                  </div>
                  <div className="mt-2 h-2 rounded-full bg-well">
                    <motion.div className="h-2 rounded-full" style={{ background: model ? "var(--ink)" : "color-mix(in oklab, var(--ink) 32%, transparent)" }}
                      initial={reduce ? false : { width: 0 }} whileInView={{ width: `${Math.max(1.5, (b.mse / maxTest) * 100)}%` }} viewport={{ once: true }} transition={{ delay: i * 0.1, duration: 0.9, ease }} />
                  </div>
                  <div className="mt-1.5 text-[0.78rem] text-ink-3">{b.note}</div>
                </li>
              );
            })}
          </ul>
          <p className="mt-7 rounded-[var(--radius-inner)] bg-well p-4 text-sm text-ink-2">
            The model is {BOOTSTRAP.difference.toFixed(2)} better than the three-round average, but the 95% range of that gap runs from {BOOTSTRAP.low.toFixed(2)} to +{BOOTSTRAP.high.toFixed(2)}. Zero is inside it, so the two are tied.
          </p>
        </div>

        <div className="glass rounded-[var(--radius-card)] p-6 sm:p-8">
          <h3 className="text-lg font-semibold">The same test at seven points in time</h3>
          <p className="mt-1 text-sm text-ink-3">Each time, both methods see only the data before the date and are scored on the next 10 rounds.</p>
          <div className="mt-6 flex gap-5 text-[0.78rem] text-ink-3">
            <span className="flex items-center gap-1.5"><span className="h-2 w-4 rounded-full bg-ink" />Model</span>
            <span className="flex items-center gap-1.5"><span className="h-2 w-4 rounded-full bg-ink/30" />Last 3 rounds</span>
          </div>
          <table className="mt-4 w-full" aria-label="Error at seven cut points">
            <thead className="sr-only"><tr><th>Cut at</th><th>Model and last-three-rounds error</th></tr></thead>
            <tbody>
              {BACKTEST.map((b) => (
                <tr key={b.cut}>
                  <th scope="row" className="tabular w-20 py-2 pr-3 text-left align-middle text-sm font-normal text-ink-2">{b.cut}</th>
                  <td className="py-2">
                    {[{ v: b.model, c: "var(--ink)", label: "Model" }, { v: b.lookup, c: "color-mix(in oklab, var(--ink) 30%, transparent)", label: "Last 3 rounds" }].map((bar) => (
                      <div key={bar.label} className="flex items-center gap-2 py-[3px]">
                        <motion.div className="h-1.5 rounded-full" style={{ background: bar.c }} initial={reduce ? false : { width: 0 }} whileInView={{ width: `${(bar.v / maxBack) * 84}%` }} viewport={{ once: true }} transition={{ duration: 0.8, ease }} />
                        <span className="tabular text-[0.75rem] text-ink-3"><span className="sr-only">{bar.label} </span>{bar.v.toFixed(1)}</span>
                      </div>
                    ))}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
          <p className="mt-6 rounded-[var(--radius-inner)] bg-well p-4 text-sm text-ink-2">
            Averaged over these cuts the three-round average wins, {BACKTEST_MEAN.lookup.toFixed(2)} against {BACKTEST_MEAN.model.toFixed(2)}. It adapted faster after the 2020 shock, when participation moved quickly.
          </p>
        </div>
      </div>

      <div className="mt-6 grid gap-6 md:grid-cols-3">
        {[
          { title: "Works without recent data", body: "The average needs the last three surveys. The model answers for any group and month from 2005 to 2026." },
          { title: "Draws the whole pattern", body: "One model produces both age curves at once, which is the chart at the top of this page." },
          { title: "Has a measured error", body: meta ? `On held-out months it misses by ${meta.test_metrics.RMSE.toFixed(1)} points (RMSE) and ${meta.test_metrics.MAE.toFixed(1)} on average.` : "On held-out months it misses by about 1.8 points." },
        ].map((c) => (
          <div key={c.title} className="rounded-[var(--radius-card)] border border-line p-6">
            <h3 className="font-semibold">{c.title}</h3>
            <p className="mt-2 text-sm text-ink-2">{c.body}</p>
          </div>
        ))}
      </div>
      <p className="mt-6 text-center text-[0.78rem] text-ink-3">Figures from {EVALUATION_SOURCE}, entered by hand.</p>
    </Section>
  );
}
