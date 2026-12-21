import React from "react";
import AppChrome from "./AppChrome";

export const LEAGUE_NAMES = {
  PD: "La Liga",
  PL: "Premier League",
  SA: "Serie A",
  BL1: "Bundesliga",
  FL1: "Ligue 1",
  CL: "Champions League",
};

// "2026-09-20" -> "Sat 20 Sep". Parsed as a calendar date so the day never shifts with the viewer's timezone.
export function formatDay(isoDate, { weekday = true } = {}) {
  const [y, m, d] = (isoDate || "").slice(0, 10).split("-").map(Number);
  if (!y || !m || !d) return isoDate || "";
  return new Date(y, m - 1, d).toLocaleDateString(undefined, {
    ...(weekday && { weekday: "short" }),
    day: "numeric",
    month: "short",
  });
}

export function SiteHeader({ back = false }) {
  return <AppChrome back={back} />;
}

export function PageShell({ back, children }) {
  return (
    <>
      <SiteHeader back={back} />
      <main id="main-content" tabIndex={-1} className="app-content">
        <div className="page-content">{children}</div>
      </main>
    </>
  );
}

export function Section({ title, aside, children, className = "" }) {
  return (
    <section
      className={`content-section bg-surface border border-line rounded-[6px] p-3 flex flex-col gap-2 min-w-0 ${className}`}
    >
      <div className="flex items-baseline justify-between gap-3 border-b border-line/50 pb-1.5">
        <h2 className="text-xs font-semibold tracking-wide uppercase text-fg">{title}</h2>
        {aside && <div className="text-xs font-mono text-muted">{aside}</div>}
      </div>
      {children}
    </section>
  );
}

export function ErrorNote({ children }) {
  return (
    <p role="alert" className="text-xs text-live font-medium">
      {children}
    </p>
  );
}

export function EmptyNote({ children }) {
  return <p className="text-xs text-muted py-2">{children}</p>;
}

export function SkeletonRows({ rows = 5, className = "" }) {
  return (
    <div className={`flex flex-col gap-2 ${className}`} aria-busy="true" aria-label="Loading">
      {Array.from({ length: rows }, (_, i) => (
        <div key={i} className="flex items-center gap-2 h-7">
          <div className="skeleton w-5 h-5 rounded-[6px]" />
          <div className="skeleton h-3" style={{ width: `${55 - ((i * 13) % 25)}%` }} />
          <div className="skeleton h-3 w-8 ml-auto" />
        </div>
      ))}
    </div>
  );
}
