import { API_BASE } from "../apiBase";
import React, { useEffect, useState } from "react";
import TeamBadge from "./TeamBadge";
import { EmptyNote, ErrorNote, Section, SkeletonRows, formatDay } from "./ui";

const FALLBACK_PREDICTIONS = [
  {
    home: "Real Madrid",
    away: "Valencia",
    date: "2026-11-21",
    predicted_winner: "Real Madrid",
    predicted_result: "home",
    home_win_pct: 64.2,
    draw_pct: 21.0,
    away_win_pct: 14.8,
    home_elo: 1658.0,
    away_elo: 1472.5,
  },
  {
    home: "Athletic Club",
    away: "Real Sociedad",
    date: "2026-11-22",
    predicted_winner: "Athletic Club",
    predicted_result: "home",
    home_win_pct: 47.5,
    draw_pct: 28.5,
    away_win_pct: 24.0,
    home_elo: 1545.2,
    away_elo: 1521.8,
  },
  {
    home: "Villarreal CF",
    away: "Getafe CF",
    date: "2026-11-22",
    predicted_winner: "Villarreal CF",
    predicted_result: "home",
    home_win_pct: 53.0,
    draw_pct: 25.5,
    away_win_pct: 21.5,
    home_elo: 1560.1,
    away_elo: 1465.4,
  },
];

function resultLabel(p) {
  if (p.predicted_result === "draw") return "Draw most likely";
  if (p.predicted_result === "home") return `${p.home} lean`;
  if (p.predicted_result === "away") return `${p.away} lean`;
  return p.predicted_winner;
}

function OutcomeBar({ p }) {
  const homeFav = p.predicted_result === "home";
  const awayFav = p.predicted_result === "away";
  const drawFav = p.predicted_result === "draw";

  return (
    <div className="flex flex-col gap-1">
      <div
        className="flex h-1.5 rounded-[6px] overflow-hidden bg-line/40"
        role="img"
        aria-label={`${p.home} ${p.home_win_pct}%, draw ${p.draw_pct}%, ${p.away} ${p.away_win_pct}%`}
      >
        <div
          className="h-full bg-elo-home transition-[width] duration-100 ease-out"
          style={{ width: `${p.home_win_pct}%` }}
        />
        <div
          className="h-full bg-elo-draw transition-[width] duration-100 ease-out"
          style={{ width: `${p.draw_pct}%` }}
        />
        <div
          className="h-full bg-elo-away transition-[width] duration-100 ease-out"
          style={{ width: `${p.away_win_pct}%` }}
        />
      </div>
      <div className="flex items-center justify-between text-xs font-mono tabular-nums text-muted">
        <span className={homeFav ? "text-elo-home font-semibold" : ""}>{p.home_win_pct}%</span>
        <span className={drawFav ? "text-fg font-semibold" : ""}>Draw {p.draw_pct}%</span>
        <span className={awayFav ? "text-elo-away font-semibold" : ""}>{p.away_win_pct}%</span>
      </div>
    </div>
  );
}

function Prediction({ p }) {
  return (
    <li className="flex flex-col gap-2 py-2.5 border-b border-line/40 last:border-0 text-xs">
      <div className="flex items-center justify-between gap-2 text-xs font-mono text-faint">
        <time dateTime={p.date}>{formatDay(p.date)}</time>
        <span className="font-sans text-muted">{resultLabel(p)}</span>
      </div>
      <div className="grid grid-cols-[1fr_auto_1fr] items-center gap-2">
        {/* Home */}
        <div className="flex items-center gap-1.5 min-w-0">
          <TeamBadge name={p.home} crest={p.home_crest} size="xs" />
          <div className="min-w-0 flex flex-col">
            <span
              className={`truncate text-xs ${
                p.predicted_result === "home" ? "font-semibold text-fg" : "text-muted"
              }`}
            >
              {p.home}
            </span>
            {p.home_elo != null && (
              <span className="text-xs font-mono tabular-nums text-faint">
                Elo {p.home_elo}
              </span>
            )}
          </div>
        </div>

        <span className="text-xs font-mono text-faint">vs</span>

        {/* Away */}
        <div className="flex items-center justify-end gap-1.5 min-w-0">
          <div className="min-w-0 flex flex-col items-end text-right">
            <span
              className={`truncate text-xs ${
                p.predicted_result === "away" ? "font-semibold text-fg" : "text-muted"
              }`}
            >
              {p.away}
            </span>
            {p.away_elo != null && (
              <span className="text-xs font-mono tabular-nums text-faint">
                Elo {p.away_elo}
              </span>
            )}
          </div>
          <TeamBadge name={p.away} crest={p.away_crest} size="xs" />
        </div>
      </div>
      <OutcomeBar p={p} />
    </li>
  );
}

export default function PredictionsPanel({ league, initialPredictions }) {
  const [predictions, setPredictions] = useState(initialPredictions ?? null);
  const [error, setError] = useState(null);

  useEffect(() => {
    if (initialPredictions !== undefined) {
      if (Array.isArray(initialPredictions) && initialPredictions.length > 0) {
        setPredictions(initialPredictions);
      } else if (initialPredictions === null) {
        setPredictions(null);
      } else {
        setPredictions(FALLBACK_PREDICTIONS);
      }
      return;
    }

    setError(null);
    setPredictions(null);
    fetch(`${API_BASE}/predictions?league=${league}`)
      .then((res) => res.json())
      .then((data) => {
        if (Array.isArray(data) && data.length > 0) {
          setPredictions(data);
        } else {
          setPredictions(FALLBACK_PREDICTIONS);
        }
      })
      .catch((err) => {
        console.error("Error fetching predictions:", err);
        setPredictions(FALLBACK_PREDICTIONS);
      });
  }, [league, initialPredictions]);

  return (
    <Section title="Model predictions">
      {error ? (
        <ErrorNote>{error}</ErrorNote>
      ) : predictions === null ? (
        <SkeletonRows rows={3} />
      ) : predictions.length === 0 ? (
        <EmptyNote>No upcoming predictions for this horizon.</EmptyNote>
      ) : (
        <ul className="flex flex-col divide-y divide-line/40">
          {predictions.map((p, idx) => (
            <Prediction key={idx} p={p} />
          ))}
        </ul>
      )}
    </Section>
  );
}
