import React, { useEffect, useState } from "react";
import { API_BASE } from "../apiBase";
import TodayGames from "./TodayGames";
import LeagueSelector from "./LeagueSelector";
import StandingsTable from "./StandingsTable";
import MatchesTable from "./MatchesTable";
import EloRatingsTable from "./EloRatingsTable";
import PredictionsPanel from "./PredictionsPanel";
import ModelStrip from "./ModelStrip";
import { LEAGUE_NAMES, PageShell } from "./ui";

export default function Dashboard() {
  const [selectedLeague, setSelectedLeague] = useState("PD");
  const [leagues, setLeagues] = useState([]);
  const [overview, setOverview] = useState(null);
  const [overviewError, setOverviewError] = useState(null);

  useEffect(() => {
    let cancelled = false;
    setOverview(null);
    setOverviewError(null);

    fetch(`${API_BASE}/dashboard-overview?league=${selectedLeague}`)
      .then((res) => res.json())
      .then((data) => {
        if (cancelled) return;
        if (data && typeof data === "object" && !Array.isArray(data) && !data.error) {
          setOverview(data);
          if (Array.isArray(data.leagues) && data.leagues.length > 0) {
            setLeagues(data.leagues);
          }
        } else if (data && data.error) {
          setOverviewError(data.error);
        } else {
          setOverviewError("Unexpected overview format");
        }
      })
      .catch((err) => {
        if (cancelled) return;
        console.error("Error fetching dashboard overview:", err);
        setOverviewError("Could not reach backend");
      });

    return () => {
      cancelled = true;
    };
  }, [selectedLeague]);

  const current = leagues.find((l) => l.code === selectedLeague);
  const selectedLeagueName =
    overview?.league_name || current?.name || LEAGUE_NAMES[selectedLeague] || "";

  // SWR hydration helper
  const getInitial = (key) => {
    if (overview) return overview[key];
    if (overviewError) return undefined;
    return null;
  };

  return (
    <PageShell>
      <div className="flex flex-col gap-4">
        {/* Above the fold: Model strip carrying the app's real, backtested numbers */}
        <ModelStrip />

        {/* Live, Finished, and Upcoming Match Rows answering the first screen question */}
        <TodayGames initialMatches={getInitial("today_matches")} />

        {/* League Selector & Details */}
        <section className="flex flex-col gap-3" aria-labelledby="league-heading">
          <div className="flex flex-wrap items-center justify-between gap-2 pt-2 border-t border-line">
            <div className="flex items-baseline gap-2">
              <h2 id="league-heading" className="text-base font-semibold tracking-tight text-fg">
                {selectedLeagueName}
              </h2>
              {current?.country && (
                <span className="text-xs text-muted font-normal">({current.country})</span>
              )}
            </div>
            <LeagueSelector
              league={selectedLeague}
              onChange={setSelectedLeague}
              onLeaguesLoaded={setLeagues}
            />
          </div>

          {/* Two-column dense layout: full standings on left, recent results + tips on right */}
          <div className="grid grid-cols-1 lg:grid-cols-12 gap-3">
            <div className="lg:col-span-7 min-w-0">
              <StandingsTable
                league={selectedLeague}
                initialStandings={getInitial("standings")}
              />
            </div>
            <div className="lg:col-span-5 flex flex-col gap-3 min-w-0">
              <MatchesTable
                league={selectedLeague}
                leagueName={selectedLeagueName}
                initialMatches={getInitial("matches")}
              />
              <PredictionsPanel
                league={selectedLeague}
                initialPredictions={getInitial("predictions")}
              />
              <EloRatingsTable
                league={selectedLeague}
                compact
                initialPayload={getInitial("ratings")}
              />
            </div>
          </div>
        </section>
      </div>
    </PageShell>
  );
}
