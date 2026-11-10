import React from "react";
import { Link } from "react-router-dom";
import { useFavorites } from "../favorites";
import NewsFeed from "./NewsFeed";
import TeamBadge from "./TeamBadge";
import { PageShell, Section } from "./ui";

export default function FeedPage() {
  const { favorites } = useFavorites();
  const teamNames = favorites.map((f) => f.name);

  return (
    <PageShell back>
      <div className="section-introduction">
        <h1>Your news</h1>
        <p className="mt-2">The latest reporting on the clubs you follow.</p>
      </div>
      {favorites.length > 0 && <nav className="news-following" aria-label="Followed clubs">
        {favorites.map((team) => <Link key={`${team.league}:${team.name}`} to={`/team/${team.league}/${encodeURIComponent(team.name)}`}><TeamBadge name={team.name} league={team.league} size="sm" />{team.name}</Link>)}
      </nav>}
      <Section title="Latest stories" aside={favorites.length ? `${favorites.length} team${favorites.length === 1 ? "" : "s"}` : null}>
        {favorites.length ? (
          <NewsFeed teams={teamNames} />
        ) : (
          <p className="text-sm text-muted py-2">
            Follow a team to see their news here.{" "}
            <Link to="/" className="text-fg hover:underline">
              Browse teams →
            </Link>
          </p>
        )}
      </Section>
    </PageShell>
  );
}
