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

  if (error) return <p className="text-xs text-live">{error}</p>;

  return (
    <nav aria-label="Choose league" className="overflow-x-auto [scrollbar-width:none]">
      <ul className="flex items-center gap-2 border-b border-line text-xs font-medium">
        {leagues.map((l) => {
          const active = l.code === league;
          return (
            <li key={l.code}>
              <button
                type="button"
                aria-current={active ? "true" : undefined}
                onClick={() => onChange(l.code)}
                className={`py-1.5 px-2.5 transition-colors duration-100 relative ${
                  active
                    ? "text-fg font-semibold border-b-2 border-accent -mb-[1px]"
                    : "text-muted hover:text-fg"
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
