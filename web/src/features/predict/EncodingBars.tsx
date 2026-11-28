import type { EncodedValue } from "@/api/types";

const CATEGORY = ["Sex_", "AgeGroup_", "MethodEra_", "CovidPhase_"];
const pretty = (name: string) => name.replace("_", " · ").replace("CovidPhase", "COVID phase").replace("MethodEra", "Method era").replace("AgeGroup", "Age group");

export function EncodingBars({ encoding }: { encoding: EncodedValue[] }) {
  return (
    <ul className="tabular grid gap-x-10 gap-y-1 text-[0.84rem] sm:grid-cols-2" aria-label="The 19 numbers the model receives">
      {encoding.map((item) => {
        const isCategory = CATEGORY.some((p) => item.name.startsWith(p));
        const on = item.value === 1;
        const width = Math.min(50, (Math.abs(item.value) / 2) * 50);
        return (
          <li key={item.name} className="grid grid-cols-[minmax(0,1fr)_5rem_2.75rem] items-center gap-3 border-b border-line py-1.5">
            <span className={`leading-tight ${isCategory && !on ? "text-ink-3" : "text-ink"}`}>{pretty(item.name)}</span>
            {isCategory ? (
              <span className={`h-3.5 w-3.5 rounded-[5px] ${on ? "bg-ink" : "border border-line"}`} aria-label={on ? "on" : "off"} />
            ) : (
              <span className="relative h-2.5 w-full">
                <span className="absolute inset-y-0 left-1/2 w-px bg-line" />
                <span className="absolute inset-y-0 rounded-full bg-ink/70" style={item.value >= 0 ? { left: "50%", width: `${width}%` } : { right: "50%", width: `${width}%` }} />
              </span>
            )}
            <span className="text-right">{isCategory ? (on ? "1" : "0") : item.value.toFixed(2)}</span>
          </li>
        );
      })}
    </ul>
  );
}
