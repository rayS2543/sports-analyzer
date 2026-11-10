import { API_BASE } from "../apiBase";
import React, { useEffect, useState } from "react";

export default function LeagueSelector({ league, onChange, onLeaguesLoaded }) {
  const [leagues, setLeagues] = useState([]);
  const [error, setError] = useState(null);

  useEffect(() => {
    fetch(`${API_BASE}/leagues`)
      .then((res) => res.json())
      .then((data) => {
        if (Array.isArray(data)) {
          setLeagues(data);
          if (onLeaguesLoaded) onLeaguesLoaded(data);
        } else {
          setError(data.error || "Failed to load leagues");
        }
      })
      .catch((err) => {
        console.error("Error fetching leagues:", err);
        setError("Could not reach the backend");
      });
  }, []);

  if (error) return <p className="text-sm text-loss">{error}</p>;

  return (
    <nav aria-label="Choose league" className="-mx-4 px-4 sm:mx-0 sm:px-0 overflow-x-auto [scrollbar-width:none]">
      <ul className="league-segments">
        {leagues.map((l) => {
          const active = l.code === league;
          return (
            <li key={l.code}>
              <button
                type="button"
                aria-current={active ? "true" : undefined}
                onClick={() => onChange(l.code)}
                className={`relative text-sm font-medium transition-colors duration-150 ${
                  active ? "text-fg" : "text-muted hover:text-fg"
                }`}
              >
                {l.name}
              </button>
            </li>
          );
        })}
      </ul>
    </nav>
  );
}
