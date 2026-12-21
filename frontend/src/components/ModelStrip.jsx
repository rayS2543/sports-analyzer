import React from "react";

/**
 * Model Performance Strip
 * Carries the app's real, backtested metrics in the app's exact words:
 * - 48.7% overall accuracy
 * - 64.9% decisive matches
 * - 42.0% home-pick baseline
 * - 1,752 backtested matches (2024-25, 5 leagues)
 * No other statistics are invented.
 */
export default function ModelStrip() {
  return (
    <aside
      aria-label="Model performance"
      className="w-full bg-surface border border-line rounded-[6px] px-3 py-2 flex flex-wrap items-center justify-between gap-y-2 gap-x-6 text-xs text-muted"
    >
      <div className="flex items-center gap-2">
        <span className="w-1.5 h-1.5 rounded-full bg-accent" aria-hidden="true" />
        <span className="font-semibold text-fg uppercase tracking-wider text-xs">
          Model Performance
        </span>
      </div>

      <div className="flex flex-wrap items-center gap-x-6 gap-y-1 font-mono text-[12px] tabular-nums">
        <div className="flex items-center gap-1.5">
          <span className="font-semibold text-fg">48.7%</span>
          <span className="font-sans text-muted text-xs">overall accuracy</span>
        </div>

        <div className="flex items-center gap-1.5">
          <span className="font-semibold text-fg">64.9%</span>
          <span className="font-sans text-muted text-xs">decisive matches</span>
        </div>

        <div className="flex items-center gap-1.5">
          <span className="font-semibold text-fg">42.0%</span>
          <span className="font-sans text-muted text-xs">home-pick baseline</span>
        </div>

        <div className="flex items-center gap-1.5 text-faint">
          <span className="font-semibold text-muted">1,752</span>
          <span className="font-sans text-xs">matches backtested (2024-25, 5 leagues)</span>
        </div>
      </div>
    </aside>
  );
}
