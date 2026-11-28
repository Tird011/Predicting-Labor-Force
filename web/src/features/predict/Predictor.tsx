import { useMemo, useState } from "react";
import { AnimatePresence, motion, useReducedMotion } from "motion/react";
import { useMutation } from "@tanstack/react-query";
import { get } from "@/api/client";
import type { AgeGroup, Explanation, Prediction, Sex } from "@/api/types";
import { AGE_GROUPS, MONTHS, ageLabel, monthYear } from "@/lib/constants";
import { sexColor, usePalette } from "@/lib/palette";
import { useStage } from "@/state/stage";
import { Section, Segmented, Stat } from "@/components/ui";
import { FIRST, LAST, inRange, parseBatch, type BatchInput } from "./parseBatch";
import { Trace } from "./Trace";
import { download, toCsv, usePredictionLog, type LogEntry } from "./usePredictionLog";

type Mode = "single" | "batch";
const YEARS = Array.from({ length: LAST.year - FIRST.year + 1 }, (_, i) => FIRST.year + i);
const API_ORIGIN = (import.meta.env.VITE_API_URL || (typeof window !== "undefined" ? window.location.origin : "")).replace(/\/$/, "");
const EXAMPLE = "sex,age_group,date\nFemale,35-44,2025-07\nMale,15-24,2026-09\nFemale,65+,2010-01";

function useCopy() {
  const [copied, setCopied] = useState<string | null>(null);
  const copy = async (key: string, text: string) => {
    try {
      await navigator.clipboard.writeText(text);
      setCopied(key);
      window.setTimeout(() => setCopied((c) => (c === key ? null : c)), 1600);
    } catch {
      setCopied(null);
    }
  };
  return { copied, copy };
}

function toEntry(p: Prediction | Explanation): Omit<LogEntry, "id" | "at"> {
  return {
    sex: p.input.sex, age: p.input.age_group, year: p.input.year, month: p.input.month,
    prediction: p.prediction, low: p.band.low, high: p.band.high, actual: p.actual, lookup: p.lookup.value,
  };
}

function SingleForm({ onResult }: { onResult: (e: Explanation) => void }) {
  const { round, selected } = useStage();
  const palette = usePalette();
  const [sex, setSex] = useState<Sex>(selected.sex);
  const [age, setAge] = useState<AgeGroup>(selected.age);
  const [year, setYear] = useState(round.year);
  const [month, setMonth] = useState(round.month);
  const valid = inRange(year, month);

  const mutation = useMutation({
    mutationFn: () => get<Explanation>("/explain", { sex, age_group: age, year, month }),
    onSuccess: onResult,
  });

  const useChart = () => {
    setSex(selected.sex);
    setAge(selected.age);
    setYear(round.year);
    setMonth(round.month);
  };

  return (
    <form
      onSubmit={(e) => { e.preventDefault(); if (valid) mutation.mutate(); }}
      className="flex flex-col gap-6"
      aria-describedby="form-status"
    >
      <fieldset>
        <legend className="mb-2.5 text-sm font-medium">Sex</legend>
        <Segmented label="Sex" fill value={sex} onChange={setSex}
          options={[{ value: "Male", label: "Men", dot: sexColor(palette, "Male") }, { value: "Female", label: "Women", dot: sexColor(palette, "Female") }]} />
      </fieldset>
      <fieldset>
        <legend className="mb-2.5 text-sm font-medium">Age group</legend>
        <Segmented label="Age group" size="sm" fill value={age} onChange={setAge} options={AGE_GROUPS.map((a) => ({ value: a, label: ageLabel(a) }))} />
      </fieldset>
      <fieldset>
        <legend className="mb-2.5 text-sm font-medium">Survey month</legend>
        <div className="grid grid-cols-[1.4fr_1fr] gap-2">
          <label className="sr-only" htmlFor="pf-month">Month</label>
          <select id="pf-month" className="field" value={month} onChange={(e) => setMonth(Number(e.target.value))} aria-invalid={!valid}>
            {MONTHS.map((m, i) => <option key={m} value={i + 1}>{m}</option>)}
          </select>
          <label className="sr-only" htmlFor="pf-year">Year</label>
          <select id="pf-year" className="field" value={year} onChange={(e) => setYear(Number(e.target.value))} aria-invalid={!valid}>
            {YEARS.map((y) => <option key={y} value={y}>{y}</option>)}
          </select>
        </div>
        <p id="form-status" className={`mt-2 text-[0.8rem] ${valid ? "text-ink-3" : "text-danger"}`} role={valid ? undefined : "alert"}>
          {valid ? "Any month from April 2005 to September 2026. Months without a survey still get a prediction." : `${monthYear(year, month)} is outside the model's range. Choose April 2005 to September 2026.`}
        </p>
      </fieldset>
      <div className="flex flex-wrap items-center gap-2">
        <button type="submit" className="btn btn-primary min-w-36" disabled={!valid || mutation.isPending}>
          {mutation.isPending ? "Predicting…" : "Predict"}
        </button>
        <button type="button" onClick={useChart} className="btn btn-quiet">Use chart selection</button>
      </div>
      {mutation.isError && <p role="alert" className="text-sm text-danger">{(mutation.error as Error).message}</p>}
    </form>
  );
}

function RunElsewhere({ data }: { data: Explanation }) {
  const { copied, copy } = useCopy();
  const { sex, age_group, year, month } = data.input;
  const curl = `curl "${API_ORIGIN}/api/v1/predict?sex=${sex}&age_group=${encodeURIComponent(age_group)}&year=${year}&month=${month}"`;
  const cli = `python tools/predict_cli.py --sex ${sex} --age-group ${age_group} --year ${year} --month ${month}`;
  return (
    <div className="grid min-w-0 grid-cols-[minmax(0,1fr)] gap-2">
      {[{ key: "cli", label: "Terminal tool", text: cli }, { key: "api", label: "API request", text: curl }].map((c) => (
        <div key={c.key} className="flex min-w-0 items-center gap-3 rounded-[var(--radius-field)] border border-line bg-well py-2 pl-4 pr-2">
          <span className="w-24 shrink-0 text-[0.78rem] text-ink-3 max-sm:hidden">{c.label}</span>
          <code className="min-w-0 flex-1 truncate text-[0.8rem] text-ink-2">{c.text}</code>
          <button type="button" onClick={() => copy(c.key, c.text)} className="btn btn-quiet btn-sm shrink-0">{copied === c.key ? "Copied" : "Copy"}</button>
        </div>
      ))}
    </div>
  );
}

function SingleResult({ data }: { data: Explanation | null }) {
  const palette = usePalette();
  const reduce = useReducedMotion();
  if (!data) {
    return (
      <div className="grid h-full min-h-[22rem] place-items-center rounded-[var(--radius-inner)] border border-dashed border-line p-8 text-center">
        <div className="max-w-xs">
          <div className="mx-auto mb-4 h-12 w-12 rounded-full border border-line bg-well" aria-hidden />
          <p className="font-medium">Your prediction appears here</p>
          <p className="mt-1.5 text-sm text-ink-3">Choose a group and a month, then press Predict. Each answer is saved to the log below.</p>
        </div>
      </div>
    );
  }
  const { sex, age_group, year, month } = data.input;
  const color = sexColor(palette, sex);
  return (
    <motion.div className="min-w-0" key={`${sex}${age_group}${year}${month}`} initial={reduce ? false : { opacity: 0, y: 8 }} animate={{ opacity: 1, y: 0 }} transition={{ duration: 0.4, ease: [0.16, 1, 0.3, 1] }}>
      <div className="flex items-center gap-2 text-sm text-ink-2"><span className="h-2 w-2 rounded-full" style={{ background: color }} />{sex === "Male" ? "Men" : "Women"} aged {ageLabel(age_group)}, {monthYear(year, month)}</div>
      <div className="mt-3 flex flex-wrap items-end gap-x-10 gap-y-6">
        <div>
          <div className="text-[clamp(3.6rem,7vw,5.4rem)] font-bold leading-[0.9] tracking-[-0.045em]" style={{ fontStretch: "118%" }}>{data.prediction.toFixed(1)}<span className="text-[0.5em] text-ink-3">%</span></div>
          <p className="mt-2 text-sm text-ink-3">in the labor force, likely {data.band.low.toFixed(1)} to {data.band.high.toFixed(1)}</p>
        </div>
        <dl className="grid grid-cols-2 gap-x-8 gap-y-4 pb-1">
          <Stat label="PSA survey" value={data.actual === null ? "No survey" : `${data.actual.toFixed(1)}%`} note={data.actual === null ? "Not a survey month" : `Model off by ${Math.abs(data.prediction - data.actual).toFixed(1)}`} />
          <Stat label="Last 3 rounds" value={data.lookup.value === null ? "–" : `${data.lookup.value.toFixed(1)}%`} note={data.lookup.value === null ? "No history" : "Simple average"} />
        </dl>
      </div>
      {data.in_training_data && <p className="mt-4 rounded-[var(--radius-field)] bg-well px-4 py-2.5 text-[0.8rem] text-ink-3">This round was part of the final model's training data, so the comparison with the PSA value is a fit, not a test.</p>}
      <div className="mt-6"><RunElsewhere data={data} /></div>
    </motion.div>
  );
}

interface BatchRow { input: BatchInput; result?: Prediction; error?: string }

function BatchMode({ onResults }: { onResults: (items: Prediction[]) => void }) {
  const [text, setText] = useState(EXAMPLE);
  const [rows, setRows] = useState<BatchRow[]>([]);
  const [running, setRunning] = useState(false);
  const parsed = useMemo(() => parseBatch(text), [text]);

  async function run() {
    setRunning(true);
    const out: BatchRow[] = parsed.rows.map((input) => ({ input }));
    setRows([...out]);
    let next = 0;
    const worker = async () => {
      while (next < out.length) {
        const i = next++;
        const { sex, age, year, month } = out[i].input;
        try {
          out[i] = { ...out[i], result: await get<Prediction>("/predict", { sex, age_group: age, year, month }) };
        } catch (e) {
          out[i] = { ...out[i], error: (e as Error).message };
        }
        setRows([...out]);
      }
    };
    await Promise.all(Array.from({ length: Math.min(4, out.length) }, worker));
    setRunning(false);
    onResults(out.flatMap((r) => (r.result ? [r.result] : [])));
  }

  const done = rows.filter((r) => r.result).length;
  const csv = () => download("trabaho-batch.csv", toCsv(rows.flatMap((r) => (r.result ? [{ ...toEntry(r.result), id: "", at: new Date().toISOString() }] : []))));

  return (
    <div className="grid gap-8 lg:grid-cols-[minmax(0,380px)_minmax(0,1fr)]">
      <div>
        <label htmlFor="batch" className="mb-2.5 block text-sm font-medium">Data log</label>
        <textarea id="batch" rows={9} className="field font-[inherit] text-[0.88rem]" value={text} onChange={(e) => setText(e.target.value)} spellCheck={false} aria-describedby="batch-help" />
        <p id="batch-help" className="mt-2 text-[0.8rem] text-ink-3">One row per line: sex, age group, date as YYYY-MM. Commas, tabs or spaces. Up to 200 rows.</p>
        {parsed.problems.length > 0 && (
          <ul className="mt-3 space-y-1 text-[0.8rem] text-danger" role="alert">
            {parsed.problems.slice(0, 5).map((p) => <li key={p.line}>Line {p.line}: {p.reason}</li>)}
            {parsed.problems.length > 5 && <li>{parsed.problems.length - 5} more lines need fixing</li>}
          </ul>
        )}
        <div className="mt-4 flex flex-wrap gap-2">
          <button type="button" className="btn btn-primary" disabled={running || parsed.rows.length === 0} onClick={run}>
            {running ? `Predicting ${done} of ${rows.length}…` : `Predict ${parsed.rows.length} ${parsed.rows.length === 1 ? "row" : "rows"}`}
          </button>
          <button type="button" className="btn btn-quiet" disabled={done === 0 || running} onClick={csv}>Download CSV</button>
        </div>
      </div>
      <div className="min-w-0">
        {rows.length === 0 ? (
          <div className="grid h-full min-h-[18rem] place-items-center rounded-[var(--radius-inner)] border border-dashed border-line p-8 text-center text-sm text-ink-3">
            Paste rows from a spreadsheet or a survey log, then predict them all at once.
          </div>
        ) : (
          <div className="max-h-[26rem] overflow-auto rounded-[var(--radius-inner)] border border-line">
            <table className="tabular w-full text-left text-sm">
              <thead className="sticky top-0 bg-elevated text-ink-3">
                <tr><th className="p-3 font-medium">Line</th><th className="p-3 font-medium">Group</th><th className="p-3 font-medium">Month</th><th className="p-3 text-right font-medium">Model</th><th className="p-3 text-right font-medium">PSA</th></tr>
              </thead>
              <tbody>
                {rows.map((r) => (
                  <tr key={r.input.line} className="border-t border-line">
                    <td className="p-3 text-ink-3">{r.input.line}</td>
                    <td className="p-3">{r.input.sex === "Male" ? "Men" : "Women"} {ageLabel(r.input.age)}</td>
                    <td className="p-3">{MONTHS[r.input.month - 1].slice(0, 3)} {r.input.year}</td>
                    <td className="p-3 text-right font-semibold">{r.result ? `${r.result.prediction.toFixed(1)}%` : r.error ? <span className="font-normal text-danger">{r.error}</span> : <span className="text-ink-3">…</span>}</td>
                    <td className="p-3 text-right text-ink-2">{r.result?.actual == null ? "–" : `${r.result.actual.toFixed(1)}%`}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  );
}

function LogPanel({ entries, clear }: { entries: LogEntry[]; clear: () => void }) {
  const { copied, copy } = useCopy();
  return (
    <div className="glass mt-6 rounded-[var(--radius-card)] p-5 sm:p-8">
      <div className="mb-5 flex flex-wrap items-center gap-3">
        <div className="mr-auto">
          <h3 className="text-lg font-semibold">Prediction log</h3>
          <p className="text-sm text-ink-3">{entries.length === 0 ? "Empty. Every prediction you make is added here and kept in this browser." : `${entries.length} saved in this browser, newest first.`}</p>
        </div>
        <button type="button" className="btn btn-quiet btn-sm" disabled={!entries.length} onClick={() => download("trabaho-log.csv", toCsv(entries))}>Download CSV</button>
        <button type="button" className="btn btn-quiet btn-sm" disabled={!entries.length} onClick={() => copy("json", JSON.stringify(entries, null, 2))}>{copied === "json" ? "Copied" : "Copy JSON"}</button>
        <button type="button" className="btn btn-quiet btn-sm" disabled={!entries.length} onClick={clear}>Clear log</button>
      </div>
      {entries.length > 0 && (
        <div className="max-h-80 overflow-auto rounded-[var(--radius-inner)] border border-line">
          <table className="tabular w-full text-left text-sm">
            <thead className="sticky top-0 bg-elevated text-ink-3">
              <tr><th className="p-3 font-medium">Time</th><th className="p-3 font-medium">Group</th><th className="p-3 font-medium">Month</th><th className="p-3 text-right font-medium">Model</th><th className="p-3 text-right font-medium max-sm:hidden">Range</th><th className="p-3 text-right font-medium">PSA</th></tr>
            </thead>
            <tbody>
              {entries.map((e) => (
                <tr key={e.id} className="border-t border-line">
                  <td className="p-3 text-ink-3">{new Date(e.at).toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" })}</td>
                  <td className="p-3">{e.sex === "Male" ? "Men" : "Women"} {ageLabel(e.age)}</td>
                  <td className="p-3">{MONTHS[e.month - 1].slice(0, 3)} {e.year}</td>
                  <td className="p-3 text-right font-semibold">{e.prediction.toFixed(1)}%</td>
                  <td className="p-3 text-right text-ink-3 max-sm:hidden">{e.low.toFixed(1)}–{e.high.toFixed(1)}</td>
                  <td className="p-3 text-right text-ink-2">{e.actual === null ? "–" : `${e.actual.toFixed(1)}%`}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}

export function Predictor() {
  const [mode, setMode] = useState<Mode>("single");
  const [result, setResult] = useState<Explanation | null>(null);
  const log = usePredictionLog();
  const reduce = useReducedMotion();

  const onSingle = (e: Explanation) => {
    setResult(e);
    log.add([toEntry(e)]);
  };

  return (
    <Section id="predict-title" title="Ask the model" intro="Choose a group and a month, or paste a whole log. The answer and its step-by-step trace match the terminal tool exactly.">
      <div className="glass rounded-[var(--radius-card)] p-5 sm:p-8">
        <div className="mb-8 flex flex-wrap items-center justify-between gap-4">
          <Segmented label="Prediction mode" value={mode} onChange={setMode} options={[{ value: "single", label: "One prediction" }, { value: "batch", label: "Batch from a log" }]} />
          <span className="text-sm text-ink-3">Range: April 2005 to September 2026</span>
        </div>
        <AnimatePresence mode="wait" initial={false}>
          <motion.div key={mode} initial={reduce ? false : { opacity: 0 }} animate={{ opacity: 1 }} exit={{ opacity: 0 }} transition={{ duration: 0.15 }}>
            {mode === "single" ? (
              <div className="grid gap-10 lg:grid-cols-[minmax(0,380px)_minmax(0,1fr)]">
                <SingleForm onResult={onSingle} />
                <SingleResult data={result} />
              </div>
            ) : (
              <BatchMode onResults={(items) => log.add(items.map(toEntry))} />
            )}
          </motion.div>
        </AnimatePresence>
      </div>

      {mode === "single" && result && (
        <div className="glass mt-6 rounded-[var(--radius-card)] p-5 sm:p-8">
          <div className="mb-8">
            <h3 className="text-lg font-semibold">How it got there</h3>
            <p className="text-sm text-ink-3">The model never sees a rate. It sees a sex, an age group and a date.</p>
          </div>
          <Trace key={`${result.input.sex}${result.input.age_group}${result.input.year}${result.input.month}`} data={result} />
        </div>
      )}

      <LogPanel entries={log.entries} clear={log.clear} />
    </Section>
  );
}
