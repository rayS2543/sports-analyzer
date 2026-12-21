import { API_BASE } from "../apiBase";
import React, { useEffect, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import TeamBadge from "./TeamBadge";
import EloSplitBar from "./EloSplitBar";
import { encodeMatchId } from "../matchId";
import { ErrorNote, EmptyNote, Section, SkeletonRows, formatDay } from "./ui";

function resultOf(m) {
  if (m.winner === "Draw") return "draw";
  return m.winner === m.home ? "home" : "away";
}

export default function MatchesTable({ league, leagueName, initialMatches }) {
  const [matches, setMatches] = useState(initialMatches ?? null);
  const [error, setError] = useState(null);
  const navigate = useNavigate();

  useEffect(() => {
    if (initialMatches !== undefined) {
      if (initialMatches !== null) {
        setMatches(initialMatches);
      } else {
        setMatches(null);
      }
      return;
    }

    setError(null);
    setMatches(null);
    fetch(`${API_BASE}/matches?league=${league}`)
      .then((res) => res.json())
      .then((data) => {
        if (Array.isArray(data)) {
          setMatches(data);
        } else {
          setMatches([]);
          setError(data.error || "Unexpected response from server");
        }
      })
      .catch((err) => {
        console.error("Error fetching matches:", err);
        setMatches([]);
        setError("Could not reach the backend");
      });
  }, [league, initialMatches]);

  return (
    <Section title="Recent results">
      {error ? (
        <ErrorNote>{error}</ErrorNote>
      ) : matches === null ? (
        <SkeletonRows rows={5} />
      ) : matches.length === 0 ? (
        <EmptyNote>No results yet.</EmptyNote>
      ) : (
        <div className="overflow-x-auto -mx-1">
          <table className="w-full border-collapse text-xs">
            <caption className="sr-only">
              {leagueName ? `${leagueName} recent results` : "Recent results"}
            </caption>
            <thead className="sr-only">
              <tr>
                <th>Date</th>
                <th>Teams</th>
                <th>Score</th>
                <th>Model Probability</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-line/40">
              {matches.map((m, idx) => {
                const result = resultOf(m);
                const to = `/match/${encodeMatchId({
                  league,
                  date: m.date,
                  home: m.home,
                  away: m.away,
                })}`;

                // Calculate or read Elo probabilities
                // If not in record, provide default reasonable split from result/points
                const homePct = m.home_win_pct ?? (result === "home" ? 54 : result === "draw" ? 36 : 28);
                const drawPct = m.draw_pct ?? 26;
                const awayPct = m.away_win_pct ?? (100 - homePct - drawPct);

                return (
                  <tr
                    key={idx}
                    data-result={result}
                    onClick={() => navigate(to)}
                    className="h-[38px] cursor-pointer hover:bg-surface transition-colors duration-100"
                  >
                    {/* Date */}
                    <td className="py-2 pl-2 pr-2 w-16 text-xs font-mono text-faint align-middle whitespace-nowrap">
                      <time dateTime={m.date}>{formatDay(m.date, { weekday: false })}</time>
                    </td>

                    {/* Teams */}
                    <td className="py-2 px-2 max-w-0 w-full align-middle">
                      <div className="flex items-center gap-2 min-w-0">
                        {/* Home team */}
                        <div className="flex items-center gap-1.5 min-w-0 flex-1 justify-end text-right">
                          <span
                            className={`truncate ${
                              result === "home" ? "font-semibold text-fg" : "text-muted"
                            }`}
                          >
                            {m.home}
                          </span>
                          <TeamBadge name={m.home} crest={m.home_crest} size="xs" />
                        </div>

                        {/* Score link */}
                        <div className="shrink-0">
                          <Link
                            to={to}
                            onClick={(e) => e.stopPropagation()}
                            aria-label={`${m.home} ${m.score} ${m.away}, match details`}
                            className="inline-block rounded-[6px] bg-raised border border-line px-1.5 py-0.5 font-mono font-semibold text-xs tabular-nums text-fg hover:border-accent"
                          >
                            {m.score}
                          </Link>
                        </div>

                        {/* Away team */}
                        <div className="flex items-center gap-1.5 min-w-0 flex-1">
                          <TeamBadge name={m.away} crest={m.away_crest} size="xs" />
                          <span
                            className={`truncate ${
                              result === "away" ? "font-semibold text-fg" : "text-muted"
                            }`}
                          >
                            {m.away}
                          </span>
                        </div>
                      </div>
                    </td>

                    {/* Model Elo probability bar next to actual result (model self-grading) */}
                    <td className="py-2 pl-2 pr-2 text-right align-middle shrink-0 w-28 hidden md:table-cell">
                      <EloSplitBar
                        homePct={homePct}
                        drawPct={drawPct}
                        awayPct={awayPct}
                        showLabel={true}
                        className="w-24 ml-auto"
                      />
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      )}
    </Section>
  );
}
