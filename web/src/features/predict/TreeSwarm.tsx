import { useMemo } from "react";
import { motion, useReducedMotion } from "motion/react";
import { scaleLinear } from "d3-scale";
import type { TreeVotes } from "@/api/types";
import { usePalette } from "@/lib/palette";
import { useSize } from "@/lib/useSize";

interface Props { trees: TreeVotes; prediction: number; actual: number | null; lookup: number | null; color: string; delay: number }
const BINS = 30;

export function TreeSwarm({ trees, prediction, actual, lookup, color, delay }: Props) {
  const reduce = useReducedMotion();
  const palette = usePalette();
  const [ref, size] = useSize<HTMLDivElement>({ width: 640, height: 230 });
  const width = Math.max(220, size.width);
  const pad = { left: 12, right: 12, base: 54 };

  const marks = [prediction, actual, lookup].filter((v): v is number => v !== null);
  const lo = Math.min(trees.min, ...marks) - 0.6;
  const hi = Math.max(trees.max, ...marks) + 0.6;
  const x = scaleLinear().domain([lo, hi]).range([pad.left, width - pad.right]);

  const dots = useMemo(() => {
    const bw = (hi - lo) / BINS;
    const counts = new Array<number>(BINS).fill(0);
    const placed = [...trees.votes].sort((a, b) => a - b).map((v) => {
      const b = Math.min(BINS - 1, Math.floor((v - lo) / bw));
      return { b, level: counts[b]++ };
    });
    return { placed, tallest: Math.max(...counts) };
  }, [trees.votes, lo, hi]);

  const r = 3.3;
  const height = Math.round(Math.min(340, Math.max(200, dots.tallest * r * 2.15 + pad.base + 36)));
  const baseY = height - pad.base;
  const marker = (v: number, text: string, row: number, fill: string) => {
    const anchor = x(v) > width * 0.75 ? "end" : x(v) < width * 0.25 ? "start" : "middle";
    return (
      <g>
        <line x1={x(v)} x2={x(v)} y1={baseY + 3} y2={baseY + 11} stroke={fill} strokeWidth="2" />
        <text x={x(v)} y={baseY + 27 + row * 15} textAnchor={anchor} fontSize="12" fill={fill}>{text}</text>
      </g>
    );
  };

  return (
    <div ref={ref} className="w-full">
      <svg width={width} height={height} role="img" aria-label={`Each of the ${trees.count} trees voted between ${trees.min.toFixed(1)} and ${trees.max.toFixed(1)} percent`}>
        <line x1={pad.left} x2={width - pad.right} y1={baseY} y2={baseY} stroke={palette.axis} />
        {dots.placed.map((d, i) => (
          <motion.circle
            key={i}
            cx={pad.left + ((d.b + 0.5) / BINS) * (width - pad.left - pad.right)}
            cy={baseY - r - d.level * r * 2.15}
            r={r}
            fill={color}
            initial={reduce ? false : { opacity: 0, scale: 0.4 }}
            animate={{ opacity: 0.9, scale: 1 }}
            transition={{ delay: delay + i * 0.004, duration: 0.25, ease: [0.23, 1, 0.32, 1] }}
            style={{ transformBox: "fill-box", transformOrigin: "center" }}
          />
        ))}
        <motion.g initial={reduce ? false : { opacity: 0 }} animate={{ opacity: 1 }} transition={{ delay: delay + 1.3 }}>
          <line x1={x(prediction)} x2={x(prediction)} y1={16} y2={baseY} stroke={palette.ink} strokeWidth="1.6" strokeDasharray="3 4" />
          <text x={x(prediction)} y={11} textAnchor="middle" fontSize="12" fontWeight="600" fill={palette.ink}>Average {prediction.toFixed(1)}%</text>
          {actual !== null && marker(actual, `PSA ${actual.toFixed(1)}%`, 0, palette.ink2)}
          {lookup !== null && marker(lookup, `Last 3 rounds ${lookup.toFixed(1)}%`, 1, palette.ink3)}
        </motion.g>
      </svg>
    </div>
  );
}
