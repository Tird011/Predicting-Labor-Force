import { useMemo, useState } from "react";
import { line, curveMonotoneX } from "d3-shape";
import { scaleLinear, scaleTime } from "d3-scale";
import { extent } from "d3-array";
import { useSeries } from "@/api/queries";
import { AGE_GROUPS, ageLabel } from "@/lib/constants";
import { glowFilter, sexColor, usePalette } from "@/lib/palette";
import { useSize } from "@/lib/useSize";
import { useStage } from "@/state/stage";
import { ErrorState, Loading, Section, Segmented } from "@/components/ui";

const margin = { top: 16, right: 20, bottom: 34, left: 46 };

export function GroupTimeline() {
  const { selected, select, round, patterns } = useStage();
  const palette = usePalette();
  const query = useSeries(selected.sex, selected.age);
  const [ref, size] = useSize<HTMLDivElement>({ width: 900, height: 360 });
  const [hover, setHover] = useState<number | null>(null);
  const color = sexColor(palette, selected.sex);
  const points = query.data?.points ?? [];
  const width = Math.max(260, size.width);
  const height = 360;

  const geometry = useMemo(() => {
    if (!points.length) return null;
    const dates = points.map((p) => new Date(p.date));
    const [d0, d1] = extent(dates) as [Date, Date];
    const values = points.flatMap((p) => [p.actual, p.predicted, ...(p.lookup === null ? [] : [p.lookup])]);
    const lo = Math.floor(Math.min(...values) / 5) * 5 - 5;
    const hi = Math.ceil(Math.max(...values) / 5) * 5 + 5;
    const x = scaleTime().domain([d0, d1]).range([margin.left, width - margin.right]);
    const y = scaleLinear().domain([lo, hi]).range([height - margin.bottom, margin.top]);
    return { dates, x, y, lo, hi, d0, d1 };
  }, [points, width]);

  const body = () => {
    if (query.isPending) return <Loading label="Loading history" />;
    if (query.isError || !geometry) return <ErrorState title="History is unavailable" detail={(query.error as Error | null)?.message ?? "No data returned."} onRetry={() => query.refetch()} />;
    const { x, y, dates, lo, hi } = geometry;
    const path = (get: (i: number) => number | null) =>
      line<number>().defined((i) => get(i) !== null).x((i) => x(dates[i])).y((i) => y(get(i)!)).curve(curveMonotoneX)(points.map((_, i) => i)) ?? "";
    const testX = x(new Date(patterns.test_start + "-01"));
    const nowX = x(new Date(round.date));
    const ticks = y.ticks(5).filter((t) => t >= lo && t <= hi);
    const years = x.ticks(7);
    const h = hover === null ? null : points[hover];

    return (
      <div className="relative">
        <svg
          width={width} height={height} role="img" className="touch-none"
          aria-label={`History of the participation rate for ${selected.sex === "Male" ? "men" : "women"} aged ${ageLabel(selected.age)}: PSA survey, model and average of the last 3 rounds.`}
          onPointerMove={(e) => {
            const px = e.clientX - e.currentTarget.getBoundingClientRect().left;
            let best = 0, bd = Infinity;
            dates.forEach((d, i) => { const dd = Math.abs(x(d) - px); if (dd < bd) { bd = dd; best = i; } });
            setHover(best);
          }}
          onPointerLeave={() => setHover(null)}
        >
          <rect x={testX} y={margin.top} width={Math.max(0, width - margin.right - testX)} height={height - margin.top - margin.bottom} fill={palette.ink} opacity="0.05" rx="6" />
          <text x={testX + 8} y={margin.top + 15} fontSize="11.5" fill={palette.ink2}>Test period</text>
          {ticks.map((t) => (
            <g key={t}>
              <line x1={margin.left} x2={width - margin.right} y1={y(t)} y2={y(t)} stroke={palette.grid} />
              <text x={margin.left - 10} y={y(t) + 4} textAnchor="end" fontSize="12" fill={palette.ink3} className="tabular">{t}%</text>
            </g>
          ))}
          {years.map((d) => (
            <text key={+d} x={x(d)} y={height - 10} textAnchor="middle" fontSize="12" fill={palette.ink3} className="tabular">{d.getFullYear()}</text>
          ))}
          <path d={path((i) => points[i].lookup)} fill="none" stroke={palette.ink3} strokeWidth="1.4" strokeDasharray="2 4" />
          {points.map((p, i) => <circle key={i} cx={x(dates[i])} cy={y(p.actual)} r="2.6" fill={color} opacity="0.75" />)}
          <path d={path((i) => points[i].predicted)} fill="none" stroke={color} strokeWidth="2.6" strokeLinecap="round" style={{ filter: glowFilter(palette, color) }} />
          <line x1={nowX} x2={nowX} y1={margin.top} y2={height - margin.bottom} stroke={palette.ink} strokeWidth="1.4" />
          {h && hover !== null && <line x1={x(dates[hover])} x2={x(dates[hover])} y1={margin.top} y2={height - margin.bottom} stroke={palette.axis} strokeDasharray="3 4" />}
        </svg>
        {h && hover !== null && (
          <div className="glass-strong pointer-events-none absolute top-2 w-52 rounded-[var(--radius-inner)] p-3.5 text-sm" style={{ left: Math.min(width - 200, Math.max(8, x(dates[hover]) + 14)) }}>
            <div className="font-semibold">{dates[hover].toLocaleDateString("en", { month: "long", year: "numeric", timeZone: "UTC" })}</div>
            <div className="tabular mt-1 text-xs text-ink-3">
              <div>PSA survey <b className="text-ink">{h.actual.toFixed(1)}%</b></div>
              <div>Model <b className="text-ink">{h.predicted.toFixed(1)}%</b></div>
              <div>Last 3 rounds <b className="text-ink">{h.lookup === null ? "–" : `${h.lookup.toFixed(1)}%`}</b></div>
            </div>
          </div>
        )}
      </div>
    );
  };

  const who = `${selected.sex === "Male" ? "Men" : "Women"} ${ageLabel(selected.age)}`;
  return (
    <Section id="history-title" title="Twenty-one years, one group" intro="Dots are the PSA survey, the line is the model, and the dotted line is the simple average of the last three rounds.">
      <div className="glass rounded-[var(--radius-card)] p-5 sm:p-8">
        <div className="mb-6 flex flex-wrap items-center gap-3">
          <div className="mr-auto text-xl font-semibold tracking-tight" style={{ fontStretch: "112%" }}>{who}</div>
          <Segmented label="Sex" size="sm" value={selected.sex} onChange={(sex) => select({ ...selected, sex })}
            options={[{ value: "Male", label: "Men", dot: palette.male }, { value: "Female", label: "Women", dot: palette.female }]} />
          <Segmented label="Age group" size="sm" value={selected.age} onChange={(age) => select({ ...selected, age })} options={AGE_GROUPS.map((a) => ({ value: a, label: ageLabel(a) }))} />
        </div>
        <div ref={ref} className="w-full">{body()}</div>
        <p className="mt-4 max-w-[70ch] text-sm text-ink-3">Before the shaded test period, the line is a fit to rounds the model trained on. Only the test period was held back to measure accuracy. The solid vertical line marks the month on the main chart.</p>
      </div>
    </Section>
  );
}
