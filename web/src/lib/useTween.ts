import { useEffect, useRef, useState } from "react";
import { useReducedMotion } from "motion/react";

const easeOut = (t: number) => 1 - Math.pow(1 - t, 3);

export function useTween(target: number[], duration = 480): number[] {
  const reduce = useReducedMotion();
  const [value, setValue] = useState(target);
  const current = useRef(target);
  const frame = useRef(0);

  useEffect(() => {
    cancelAnimationFrame(frame.current);
    if (reduce || target.length !== current.current.length) {
      current.current = target;
      setValue(target);
      return;
    }
    const from = current.current.slice();
    const start = performance.now();
    const tick = (now: number) => {
      const t = Math.min(1, (now - start) / duration);
      const k = easeOut(t);
      current.current = target.map((to, i) => from[i] + (to - from[i]) * k);
      setValue(current.current);
      if (t < 1) frame.current = requestAnimationFrame(tick);
    };
    frame.current = requestAnimationFrame(tick);
    return () => cancelAnimationFrame(frame.current);
  }, [target, duration, reduce]);

  return value;
}
