import React, { useEffect, useState } from "react";
import { cachedCrest, getTeams, rememberCrest } from "../teamAssets";

const SIZE_CLASSES = {
  xs: "w-4 h-4 text-xs",
  sm: "w-5 h-5 text-xs",
  md: "w-6 h-6 text-xs",
  lg: "w-8 h-8 text-sm",
  xl: "w-12 h-12 text-base",
};

function getMonogram(name) {
  if (!name) return "";
  const parts = name.trim().split(/\s+/);
  if (parts.length === 1) return parts[0].slice(0, 3).toUpperCase();
  return parts.slice(0, 3).map((p) => p[0]).join("").toUpperCase();
}

export default function TeamBadge({ name, crest, league, size = "md" }) {
  const [resolved, setResolved] = useState(null);
  const [failed, setFailed] = useState([]);
  const sizeClasses = SIZE_CLASSES[size] || SIZE_CLASSES.md;
  const src = [cachedCrest(name), crest, resolved?.name === name && resolved.crest].find(
    (url) => url && !failed.includes(url)
  );

  useEffect(() => {
    if (crest || cachedCrest(name) || !league) return;
    let active = true;
    getTeams(league)
      .then(() => {
        if (active) setResolved({ name, crest: cachedCrest(name) });
      })
      .catch(() => {});
    return () => {
      active = false;
    };
  }, [name, crest, league]);

  if (!src) {
    // Fixed slot text monogram when real crest is unavailable
    const mono = getMonogram(name);
    return (
      <span
        className={`inline-flex items-center justify-center font-mono font-semibold text-muted bg-raised border border-line rounded-[6px] select-none shrink-0 ${SIZE_CLASSES.md}`}
        title={`${name}: official crest unavailable`}
        aria-hidden="true"
      >
        {mono}
      </span>
    );
  }

  return (
    <img
      src={src}
      alt=""
      aria-hidden="true"
      title={name}
      loading="lazy"
      className={`inline-block object-contain shrink-0 ${sizeClasses}`}
      onLoad={() => rememberCrest(name, src)}
      onError={() => {
        console.warn(`[TeamBadge] Missing crest for "${name}" (${src})`);
        setFailed((urls) => [...urls, src]);
      }}
    />
  );
}
