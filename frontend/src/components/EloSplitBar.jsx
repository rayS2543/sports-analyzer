import React from "react";

/**
 * Reusable Signature Element: The Elo three-way split probability bar.
 * Displayed across live, finished, and upcoming match rows.
 * Semantic colors only:
 * - Home: elo-home (blue)
 * - Draw: elo-draw (slate/neutral)
 * - Away: elo-away (green)
 */
export default function EloSplitBar({
  homePct = 33.3,
  drawPct = 33.3,
  awayPct = 33.4,
  showLabel = true,
  className = "",
}) {
  const h = Number(homePct) || 0;
  const d = Number(drawPct) || 0;
  const a = Number(awayPct) || 0;

  // Round values cleanly for display
  const hText = `${Math.round(h)}%`;
  const dText = `${Math.round(d)}%`;
  const aText = `${Math.round(a)}%`;

  return (
    <div className={`flex flex-col gap-1 min-w-[120px] max-w-[180px] ${className}`}>
      <div
        className="flex h-1.5 w-full rounded-[6px] overflow-hidden bg-line/40"
        role="img"
        aria-label={`Model win probabilities: Home ${hText}, Draw ${dText}, Away ${aText}`}
      >
        <div
          className="bg-elo-home transition-[width] duration-100 ease-out"
          style={{ width: `${h}%` }}
          title={`Home win: ${hText}`}
        />
        <div
          className="bg-elo-draw transition-[width] duration-100 ease-out"
          style={{ width: `${d}%` }}
          title={`Draw: ${dText}`}
        />
        <div
          className="bg-elo-away transition-[width] duration-100 ease-out"
          style={{ width: `${a}%` }}
          title={`Away win: ${aText}`}
        />
      </div>
      {showLabel && (
        <div className="flex items-center justify-between text-xs font-mono tabular-nums leading-none text-muted">
          <span className="text-elo-home font-medium">{hText}</span>
          <span className="text-elo-draw">{dText}</span>
          <span className="text-elo-away font-medium">{aText}</span>
        </div>
      )}
    </div>
  );
}
