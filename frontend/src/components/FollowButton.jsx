import React from "react";
import { useFavorites } from "../favorites";

export default function FollowButton({ league, name }) {
  const { isFavorite, toggleFavorite } = useFavorites();
  const following = isFavorite(league, name);

  return (
    <button
      type="button"
      data-command={following ? "Unfollow club" : "Follow club"}
      data-shortcut="f"
      aria-keyshortcuts="Alt+Shift+f"
      onClick={() => toggleFavorite(league, name)}
      aria-pressed={following}
      className={`pressable inline-flex items-center gap-1.5 rounded-lg px-3 py-1.5 text-sm font-medium ring-1 ring-inset ${
        following ? "bg-raised text-fg ring-line" : "text-muted ring-line hover:bg-surface"
      }`}
    >
      <span aria-hidden="true">{following ? "✓" : "+"}</span>
      {following ? "Following" : "Follow"}
    </button>
  );
}
