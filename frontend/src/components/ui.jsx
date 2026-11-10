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
  const [y, m, d] = isoDate.slice(0, 10).split("-").map(Number);
  if (!y || !m || !d) return isoDate;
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
      <main id="main-content" tabIndex={-1} className="app-content"><div className="page-content">{children}</div></main>
    </>
  );
}

export function Section({ title, aside, children, className = "" }) {
  return (
    <section className={`content-section flex flex-col gap-4 min-w-0 ${className}`}>
      <div className="flex items-baseline justify-between gap-4">
        <h2 className="text-base font-semibold tracking-tight">{title}</h2>
        {aside && <div className="text-sm text-muted">{aside}</div>}
      </div>
      {children}
    </section>
  );
}

export function ErrorNote({ children }) {
  return (
    <p role="alert" className="text-sm text-loss">
      {children}
    </p>
  );
}

export function EmptyNote({ children }) {
  return <p className="text-sm text-muted py-2">{children}</p>;
}

export function SkeletonRows({ rows = 5, className = "" }) {
  return (
    <div className={`flex flex-col gap-3 ${className}`} aria-busy="true" aria-label="Loading">
      {Array.from({ length: rows }, (_, i) => (
        <div key={i} className="flex items-center gap-3">
          <div className="skeleton w-6 h-6 rounded-md" />
          <div className="skeleton h-3.5" style={{ width: `${55 - ((i * 13) % 25)}%` }} />
          <div className="skeleton h-3.5 w-8 ml-auto" />
        </div>
      ))}
    </div>
  );
}
