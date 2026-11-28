import { useMemo, useState } from "react";
import { area, line, curveMonotoneX } from "d3-shape";
import { scaleLinear, scalePoint } from "d3-scale";
import type { AgeGroup, PatternCell, Sex } from "@/api/types";
import { AGE_GROUPS, SEXES, ageLabel, cellIndex } from "@/lib/constants";
import { glowFilter, sexColor, usePalette } from "@/lib/palette";
import { useSize } from "@/lib/useSize";
import { useTween } from "@/lib/useTween";
import { useStage } from "@/state/stage";

const N = SEXES.length * AGE_GROUPS.length;

function pack(cells: PatternCell[]) {
  const model = new Array<number>(N).fill(0);
  const actual = new Array<number>(N).fill(0);
  const lookup = new Array<number>(N).fill(0);
  let hasLookup = true;
  for (const c of cells) {
    const i = cellIndex(c.sex, c.age_group);
    model[i] = c.prediction;
    actual[i] = c.actual;
    if (c.lookup === null) hasLookup = false;
    lookup[i] = c.lookup ?? c.actual;
  }
  return { values: [...model, ...actual, ...lookup], hasLookup };
}

export function PatternChart() {
  const { round, patterns, selected, select } = useStage();
  const palette = usePalette();
  const [ref, size] = useSize<HTMLDivElement>({ width: 1000, height: 440 });
  const [hover, setHover] = useState<number | null>(null);
  const [table, setTable] = useState(false);

  const packed = useMemo(() => pack(round.cells), [round]);
  const tweened = useTween(packed.values, 520);
  const model = tweened.slice(0, N);
  const actual = tweened.slice(N, 2 * N);
  const lookup = tweened.slice(2 * N);

  const width = Math.max(260, size.width);
  const height = width < 520 ? 340 : 440;
  const compact = width < 520;
  const margin = { top: 16, right: compact ? 56 : 78, bottom: 36, left: 42 };
  const x = scalePoint<AgeGroup>().domain(AGE_GROUPS).range([margin.left, width - margin.right]).padding(0.3);
  const y = scaleLinear().domain([0, 100]).range([height - margin.bottom, margin.top]);
  const band = patterns.band_half_width;

  const curve = line<{ age: AgeGroup; v: number }>().x((d) => x(d.age)!).y((d) => y(d.v)).curve(curveMonotoneX);
  const ribbon = area<{ age: AgeGroup; v: number }>().x((d) => x(d.age)!).y0((d) => y(Math.max(0, d.v - band))).y1((d) => y(Math.min(100, d.v + band))).curve(curveMonotoneX);
  const points = (sex: Sex, values: number[]) => AGE_GROUPS.map((age) => ({ age, v: values[cellIndex(sex, age)] }));
  const axisLabel = (age: AgeGroup) => (compact ? age.replace(/-.*/, "") : ageLabel(age));

  function onMove(event: React.PointerEvent<SVGSVGElement>) {
    const px = event.clientX - event.currentTarget.getBoundingClientRect().left;
    let nearest = 0;
    let best = Infinity;
    AGE_GROUPS.forEach((age, i) => {
      const d = Math.abs(x(age)! - px);
      if (d < best) { best = d; nearest = i; }
    });
    setHover(nearest);
  }

  function onClick(event: React.MouseEvent<SVGSVGElement>) {
    const box = event.currentTarget.getBoundingClientRect();
    const px = event.clientX - box.left;
    const py = event.clientY - box.top;
    let pick: { sex: Sex; age: AgeGroup } | null = null;
    let best = 40;
    for (const sex of SEXES) for (const age of AGE_GROUPS) {
      const d = Math.hypot(x(age)! - px, y(model[cellIndex(sex, age)]) - py);
      if (d < best) { best = d; pick = { sex, age }; }
    }
    if (pick) select(pick);
  }

  const hoverAge = hover === null ? null : AGE_GROUPS[hover];

  return (
    <div>
      <div className="mb-4 flex flex-wrap items-center gap-x-6 gap-y-2 text-[0.82rem] text-ink-2" aria-label="Chart key">
        <span className="flex items-center gap-2"><svg width="26" height="10" aria-hidden><path d="M1 5 C8 1 18 9 25 5" stroke={palette.ink2} strokeWidth="2.4" fill="none" strokeLinecap="round" /></svg>Model</span>
        <span className="flex items-center gap-2"><svg width="12" height="12" aria-hidden><circle cx="6" cy="6" r="4.2" fill={palette.ink} stroke={palette.surface} strokeWidth="2" /></svg>PSA survey</span>
        <span className="flex items-center gap-2"><svg width="12" height="12" aria-hidden><path d="M6 1.2 L10.8 6 L6 10.8 L1.2 6 Z" fill="none" stroke={palette.ink2} strokeWidth="1.6" /></svg>Average of last 3 rounds</span>
        <span className="flex items-center gap-2"><span className="h-2.5 w-6 rounded-[3px] bg-ink/15" />±{band.toFixed(1)} pts</span>
        <button type="button" onClick={() => setTable((t) => !t)} className="btn btn-quiet btn-sm ml-auto">{table ? "Show chart" : "Show as table"}</button>
      </div>

      <div ref={ref} className="relative w-full" style={{ height }}>
        {table ? (
          <div className="h-full overflow-auto rounded-[var(--radius-inner)] border border-line">
            <table className="tabular w-full text-left text-sm">
              <caption className="sr-only">Participation rate by sex and age group for the selected survey round</caption>
              <thead className="sticky top-0 bg-elevated text-ink-3">
                <tr><th className="p-3 font-medium">Sex</th><th className="p-3 font-medium">Age</th><th className="p-3 font-medium">Model</th><th className="p-3 font-medium">PSA survey</th><th className="p-3 font-medium">Last 3 rounds</th></tr>
              </thead>
              <tbody>
                {SEXES.flatMap((sex) => AGE_GROUPS.map((age) => {
                  const c = round.cells.find((r) => r.sex === sex && r.age_group === age)!;
                  return (
                    <tr key={sex + age} className="border-t border-line">
                      <td className="p-3">{sex === "Male" ? "Men" : "Women"}</td><td className="p-3">{ageLabel(age)}</td>
                      <td className="p-3">{c.prediction.toFixed(1)}%</td><td className="p-3">{c.actual.toFixed(1)}%</td>
                      <td className="p-3">{c.lookup === null ? "No history" : `${c.lookup.toFixed(1)}%`}</td>
                    </tr>
                  );
                }))}
              </tbody>
            </table>
          </div>
        ) : (
          <>
            <svg
              width={width} height={height} role="img"
              aria-label="Labor force participation by age group for men and women. Use the table view for exact values."
              onPointerMove={onMove} onPointerLeave={() => setHover(null)} onClick={onClick}
              className="touch-none select-none"
            >
              <defs>
                {SEXES.map((s) => (
                  <linearGradient key={s} id={`ribbon-${s}`} x1="0" x2="0" y1="0" y2="1">
                    <stop offset="0" stopColor={sexColor(palette, s)} stopOpacity="0.22" />
                    <stop offset="1" stopColor={sexColor(palette, s)} stopOpacity="0.07" />
                  </linearGradient>
                ))}
              </defs>
              {[0, 25, 50, 75, 100].map((t) => (
                <g key={t}>
                  <line x1={margin.left} x2={width - margin.right} y1={y(t)} y2={y(t)} stroke={palette.grid} />
                  <text x={margin.left - 10} y={y(t) + 4} textAnchor="end" className="tabular" fill={palette.ink3} fontSize="11.5">{t}%</text>
                </g>
              ))}
              {AGE_GROUPS.map((age) => (
                <text key={age} x={x(age)} y={height - 10} textAnchor="middle" fill={hoverAge === age ? palette.ink : palette.ink2} fontSize={compact ? 11.5 : 13} className="tabular">{axisLabel(age)}</text>
              ))}
              {compact && <text x={width - margin.right} y={margin.top - 4} textAnchor="end" fontSize="10.5" fill={palette.ink3}>Age group, by starting age</text>}
              {hoverAge && <line x1={x(hoverAge)} x2={x(hoverAge)} y1={margin.top} y2={height - margin.bottom} stroke={palette.axis} strokeDasharray="2 4" />}

              {SEXES.map((sex) => {
                const color = sexColor(palette, sex);
                return (
                  <g key={sex}>
                    <path d={ribbon(points(sex, model)) ?? ""} fill={`url(#ribbon-${sex})`} />
                    <path d={curve(points(sex, model)) ?? ""} fill="none" stroke={color} strokeWidth="3" strokeLinecap="round" style={{ filter: glowFilter(palette, color) }} />
                    {packed.hasLookup && AGE_GROUPS.map((age) => {
                      const cx = x(age)!;
                      const cy = y(lookup[cellIndex(sex, age)]);
                      return <path key={age} d={`M${cx} ${cy - 5.5} L${cx + 5.5} ${cy} L${cx} ${cy + 5.5} L${cx - 5.5} ${cy} Z`} fill="none" stroke={color} strokeWidth="1.6" opacity="0.85" />;
                    })}
                    {AGE_GROUPS.map((age) => {
                      const on = selected.sex === sex && selected.age === age;
                      return (
                        <g key={age}>
                          {on && <circle cx={x(age)} cy={y(model[cellIndex(sex, age)])} r="14" fill="none" stroke={palette.ink} strokeWidth="1.6" />}
                          <circle cx={x(age)} cy={y(actual[cellIndex(sex, age)])} r="5" fill={color} stroke={palette.surface} strokeWidth="2.2" />
                        </g>
                      );
                    })}
                    <text x={x("65+")! + 18} y={y(model[cellIndex(sex, "65+")]) + 4} fill={color} fontSize="13" fontWeight="600">{sex === "Male" ? "Men" : "Women"}</text>
                  </g>
                );
              })}
            </svg>

            {hoverAge && (
              <div className="glass-strong pointer-events-none absolute top-2 z-10 w-56 rounded-[var(--radius-inner)] p-3.5 text-sm" style={{ left: Math.min(width - 230, Math.max(4, x(hoverAge)! + 16)) }}>
                <div className="mb-2 font-semibold">Age {ageLabel(hoverAge)}</div>
                {SEXES.map((sex) => {
                  const i = cellIndex(sex, hoverAge);
                  return (
                    <div key={sex} className="mb-2 last:mb-0">
                      <div className="mb-0.5 flex items-center gap-2 text-ink-2"><span className="h-2 w-2 rounded-full" style={{ background: sexColor(palette, sex) }} />{sex === "Male" ? "Men" : "Women"}</div>
                      <div className="tabular grid grid-cols-3 text-xs text-ink-3">
                        <span>Model <b className="font-semibold text-ink">{model[i].toFixed(1)}</b></span>
                        <span>PSA <b className="font-semibold text-ink">{actual[i].toFixed(1)}</b></span>
                        <span>Avg <b className="font-semibold text-ink">{packed.hasLookup ? lookup[i].toFixed(1) : "–"}</b></span>
                      </div>
                    </div>
                  );
                })}
                <div className="mt-2 border-t border-line pt-2 text-xs text-ink-3">Click a point to select that group.</div>
              </div>
            )}
          </>
        )}
      </div>
    </div>
  );
}
