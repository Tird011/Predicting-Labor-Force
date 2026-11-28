import type { ReactNode } from "react";

export function Section({ id, title, intro, children, wide = false }: { id: string; title: string; intro?: ReactNode; children: ReactNode; wide?: boolean }) {
  return (
    <section aria-labelledby={id} className={`mx-auto px-5 py-24 sm:px-8 ${wide ? "max-w-[1280px]" : "max-w-[1180px]"}`}>
      <div className="mx-auto mb-12 max-w-3xl text-center">
        <h2 id={id} className="display scroll-mt-28 text-[clamp(2.2rem,4.6vw,3.6rem)]">{title}</h2>
        {intro && <p className="mx-auto mt-4 max-w-[58ch] text-lg text-ink-2 sm:text-xl">{intro}</p>}
      </div>
      {children}
    </section>
  );
}

export function Loading({ label }: { label: string }) {
  return (
    <div role="status" className="grid min-h-40 place-items-center text-ink-3">
      <div className="flex items-center gap-3">
        <span className="relative flex h-2.5 w-2.5"><span className="absolute inline-flex h-full w-full animate-ping rounded-full bg-ink opacity-40" /><span className="relative inline-flex h-2.5 w-2.5 rounded-full bg-ink" /></span>
        {label}
      </div>
    </div>
  );
}

export function ErrorState({ title, detail, onRetry }: { title: string; detail: string; onRetry?: () => void }) {
  return (
    <div role="alert" className="grid min-h-40 place-items-center rounded-[var(--radius-inner)] border border-line bg-well p-8 text-center">
      <div className="max-w-md">
        <h3 className="text-lg font-semibold">{title}</h3>
        <p className="mt-2 text-ink-2">{detail}</p>
        {onRetry && <button type="button" onClick={onRetry} className="btn btn-primary btn-sm mt-5">Try again</button>}
      </div>
    </div>
  );
}

export interface SegmentOption<T extends string> { value: T; label: string; dot?: string }

export function Segmented<T extends string>({ value, options, onChange, label, size = "md", fill = false }: { value: T; options: SegmentOption<T>[]; onChange: (v: T) => void; label: string; size?: "sm" | "md"; fill?: boolean }) {
  return (
    <div role="radiogroup" aria-label={label} className={`max-w-full gap-1 rounded-full border border-line bg-well p-1 ${fill ? "grid w-full" : "inline-flex flex-wrap"}`} style={fill ? { gridTemplateColumns: `repeat(${options.length}, minmax(0, 1fr))` } : undefined}>
      {options.map((o) => {
        const on = o.value === value;
        return (
          <button
            key={o.value} type="button" role="radio" aria-checked={on} onClick={() => onChange(o.value)}
            className={`flex items-center justify-center gap-2 whitespace-nowrap rounded-full font-medium transition-[background-color,color,box-shadow] duration-200 ${size === "sm" ? "px-2.5 py-1.5 text-[0.82rem]" : "px-4 py-2 text-sm"} ${on ? "bg-elevated text-ink shadow-[0_1px_3px_rgba(0,0,0,0.25),inset_0_0_0_1px_var(--line)]" : "text-ink-2 hover:text-ink"}`}
          >
            {o.dot && <span className="h-2 w-2 rounded-full" style={{ background: o.dot }} />}
            {o.label}
          </button>
        );
      })}
    </div>
  );
}

export function Stat({ label, value, note, emphasis = false }: { label: string; value: string; note?: string; emphasis?: boolean }) {
  return (
    <div>
      <dt className="text-[0.8rem] text-ink-3">{label}</dt>
      <dd className={`mt-0.5 font-semibold tracking-tight ${emphasis ? "text-[2rem] leading-none" : "text-2xl leading-none"}`}>{value}</dd>
      {note && <dd className="mt-1.5 text-[0.8rem] text-ink-3">{note}</dd>}
    </div>
  );
}
