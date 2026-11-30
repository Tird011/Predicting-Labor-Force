import { useEffect, useState } from "react";
import { useMeta } from "@/api/queries";
import { useTheme } from "@/lib/theme";

const links = [
  { href: "#pattern", label: "Pattern" },
  { href: "#predict-title", label: "Predict" },
  { href: "#history-title", label: "History" },
  { href: "#accuracy-title", label: "Accuracy" },
];

function ThemeToggle() {
  const { theme, toggle } = useTheme();
  const dark = theme === "dark";
  return (
    <button type="button" onClick={toggle} aria-label={dark ? "Switch to light mode" : "Switch to dark mode"} className="grid h-9 w-9 place-items-center rounded-full text-ink-2 transition hover:bg-well hover:text-ink">
      {dark ? (
        <svg width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" aria-hidden><circle cx="12" cy="12" r="4.2" /><path d="M12 2.5v2.2M12 19.3v2.2M4.6 4.6l1.6 1.6M17.8 17.8l1.6 1.6M2.5 12h2.2M19.3 12h2.2M4.6 19.4l1.6-1.6M17.8 6.2l1.6-1.6" /></svg>
      ) : (
        <svg width="16" height="16" viewBox="0 0 24 24" fill="currentColor" aria-hidden><path d="M20.4 14.6A8.6 8.6 0 0 1 9.4 3.6a8.8 8.8 0 1 0 11 11Z" /></svg>
      )}
    </button>
  );
}

export function Header() {
  const [scrolled, setScrolled] = useState(false);
  useEffect(() => {
    const on = () => setScrolled(window.scrollY > 12);
    on();
    window.addEventListener("scroll", on, { passive: true });
    return () => window.removeEventListener("scroll", on);
  }, []);

  return (
    <header className="fixed inset-x-0 top-3 z-40 px-3 sm:top-4">
      <div className={`mx-auto flex h-14 max-w-[1080px] items-center gap-2 rounded-full pl-5 pr-2 transition-[background-color,box-shadow,border-color] duration-300 ${scrolled ? "glass-strong" : "border border-transparent"}`}>
        <a href="#top" className="flex items-center gap-2.5 text-[1.02rem] font-semibold tracking-tight" style={{ fontStretch: "112%" }}>
          <svg width="22" height="22" viewBox="0 0 32 32" aria-hidden><path d="M3 22 C 10 22, 10 8, 16 8 S 22 20, 29 20" fill="none" stroke="var(--female)" strokeWidth="3" strokeLinecap="round" /><path d="M3 25 C 10 25, 10 12, 16 12 S 22 17, 29 17" fill="none" stroke="var(--male)" strokeWidth="3" strokeLinecap="round" /></svg>
          FFLFP
        </a>
        <nav aria-label="Sections" className="ml-auto flex items-center text-sm text-ink-2">
          {links.map((l) => (
            <a key={l.href} href={l.href} className="rounded-full px-3.5 py-2 transition hover:text-ink max-md:hidden">{l.label}</a>
          ))}
        </nav>
        <ThemeToggle />
        <a href="#predict-title" className="btn btn-primary btn-sm ml-1">Make a prediction</a>
      </div>
    </header>
  );
}

export function Footer() {
  const meta = useMeta().data;
  return (
    <footer className="border-t border-line">
      <div className="mx-auto grid max-w-[1180px] gap-8 px-5 py-12 text-sm text-ink-3 sm:px-8 md:grid-cols-[1.3fr_1fr]">
        <div>
          <div className="mb-2 font-semibold text-ink" style={{ fontStretch: "112%" }}>FFLFP</div>
          <div className="mb-2 text-ink-2">Forecasting Filipino Labor Force Participation</div>
          <p className="max-w-[60ch]">Data from the Philippine Statistics Authority Labor Force Survey (OpenSTAT), April 2005 to September 2026, grouped by sex and age. The model predicts a group's participation rate, not whether one person works.</p>
        </div>
        {meta && (
          <dl className="tabular grid grid-cols-2 gap-x-6 gap-y-3">
            <div><dt>Model</dt><dd className="text-ink">{meta.model}</dd></div>
            <div><dt>Features</dt><dd className="text-ink">Sex, age group, date</dd></div>
            <div><dt>Trained on</dt><dd className="text-ink">{meta.train_period[0]} to {meta.train_period[1]}</dd></div>
            <div><dt>Tested on</dt><dd className="text-ink">{meta.test_period[0]} to {meta.test_period[1]}</dd></div>
          </dl>
        )}
      </div>
    </footer>
  );
}
