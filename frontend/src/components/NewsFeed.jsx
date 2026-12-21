import { API_BASE } from "../apiBase";
import React, { useEffect, useRef, useState } from "react";
import { EmptyNote, ErrorNote, SkeletonRows } from "./ui";

export const TOPICS = [
  ["transfers", "Transfers"],
  ["injuries", "Injuries"],
  ["matches", "Matches"],
  ["club", "Club"],
  ["other", "Other"],
];
const LANGUAGES = { es: "Spanish", ca: "Catalan", it: "Italian", de: "German", fr: "French" };
const PAGE = 30;

export const DEFAULT_PREFS = {
  topics: TOPICS.map(([key]) => key),
  rumors: "all", // "all" | "concrete" | "official" -- applies to transfer stories only
  hiddenSources: [],
  showOriginal: true,
  pinned: null,
};

const rtf = new Intl.RelativeTimeFormat(undefined, { numeric: "auto" });
function timeAgo(iso) {
  if (!iso) return null;
  const minutes = Math.round((new Date(iso) - Date.now()) / 60000);
  if (minutes > -60) return rtf.format(minutes, "minute");
  if (minutes > -60 * 24) return rtf.format(Math.round(minutes / 60), "hour");
  return rtf.format(Math.round(minutes / 1440), "day");
}

function passesRumorFilter(article, rumors) {
  const ctx = article.context;
  if (!ctx || rumors === "all") return true;
  if (rumors === "official") return ctx.stage === "official";
  return !ctx.tentative;
}

export function applyPrefs(items, prefs) {
  return items.filter(
    (a) =>
      prefs.topics.includes(a.topic) &&
      !prefs.hiddenSources.includes(`${a.team_name}:${a.source}`) &&
      passesRumorFilter(a, prefs.rumors)
  );
}

const TONE = {
  tentative: "bg-raised text-muted ring-line",
  concrete: "bg-raised text-fg ring-line",
  official: "bg-raised text-fg ring-line",
};

export const TIERS = {
  high: ["Established source", "bg-raised text-fg ring-line"],
  medium: ["Credible, with caveats", "bg-raised text-fg ring-line"],
  club: ["Club\u2019s own site", "bg-raised text-muted ring-line"],
  mixed: ["Mixed record", "bg-raised text-muted ring-line"],
  low: ["Fan site", "bg-raised text-fg ring-line"],
};

function SourceNote({ article }) {
  const tier = TIERS[article.source_tier];
  if (!tier) return null;
  return (
    <details className="group">
      <summary className="inline-flex cursor-pointer list-none items-center gap-1.5 [&::-webkit-details-marker]:hidden">
        <span className={`rounded-md px-1.5 py-px font-medium ring-1 ring-inset ${tier[1]}`}>{tier[0]}</span>
        <span aria-hidden="true" className="text-faint transition-transform group-open:rotate-90 group-hover:text-fg">›</span>
        <span className="sr-only">About {article.source}</span>
      </summary>
      <p className="mt-1.5 max-w-[65ch] rounded-lg bg-surface px-3 py-2 text-sm text-muted ring-1 ring-inset ring-line">
        <span className="font-medium text-fg">{article.source}.</span> {article.source_about}{" "}
        <span className="text-xs text-faint">Our own judgement, not a fact-check of this story.</span>
      </p>
    </details>
  );
}

function ContextNote({ context }) {
  const tone = context.stage === "official" ? "official" : context.tentative ? "tentative" : "concrete";
  return (
    <details className="group mt-1">
      <summary className="inline-flex cursor-pointer list-none items-center gap-2 text-xs [&::-webkit-details-marker]:hidden">
        <span className={`rounded-md px-2 py-0.5 font-medium ring-1 ring-inset ${TONE[tone]}`}>{context.label}</span>
        <span className="text-faint">{context.sourcing}</span>
        <span className="text-faint group-hover:text-fg">
          How to read this <span aria-hidden="true" className="inline-block transition-transform group-open:rotate-90">›</span>
        </span>
      </summary>
      <div className="mt-2 max-w-[65ch] rounded-lg bg-surface px-3 py-2.5 text-sm text-muted ring-1 ring-inset ring-line">
        <p>{context.note}</p>
        <p className="mt-1.5 text-xs text-faint">
          An automated reading of the article’s wording and sourcing, not a verdict on whether the story is true.
        </p>
      </div>
    </details>
  );
}

function Story({ article, showTeam, showOriginal }) {
  const when = timeAgo(article.published);
  return (
    <article className="flex flex-col gap-1.5 py-4 border-b border-line/60 last:border-0">
      <div className="flex flex-wrap items-start gap-x-2 gap-y-1 text-xs text-faint">
        <span className="font-medium text-muted">{article.source}</span>
        {article.source_kind === "local" && <span className="rounded bg-raised px-1.5 py-px text-muted">Local</span>}
        <SourceNote article={article} />
        {article.translated && <span>· Machine-translated headline from {LANGUAGES[article.lang] || article.lang}</span>}
        {when && (
          <time dateTime={article.published} title={new Date(article.published).toLocaleString()}>
            · {when}
          </time>
        )}
        {showTeam && <span className="ml-auto">{article.team_name}</span>}
      </div>
      <a
        href={article.link}
        target="_blank"
        rel="noreferrer"
        className="max-w-[70ch] text-lg font-semibold leading-snug text-fg hover:text-fg hover:underline"
      >
        {article.title}
      </a>
      {showOriginal && article.original_title && (
        <p lang={article.lang} className="max-w-[70ch] text-sm italic text-faint">
          {article.original_title}
        </p>
      )}
      {article.summary && article.lang === "en" && <p className="max-w-[70ch] text-sm text-muted line-clamp-2">{article.summary}</p>}
      {article.context && <ContextNote context={article.context} />}
    </article>
  );
}

function FeedHealth({ sources, translationFailed }) {
  const failed = sources.filter((s) => !s.ok);
  return (
    <details className="text-sm text-muted">
      <summary className="cursor-pointer">Publisher availability</summary>
      <p>
        {sources.length - failed.length} of {sources.length} sources loaded
      </p>
      {failed.length > 0 && <p className="text-loss">Couldn’t load: {failed.map((s) => s.name).join(", ")}</p>}
      {translationFailed && <p>Headline translation is unavailable; read the original headline.</p>}
    </details>
  );
}

export default function NewsFeed({ teams, prefs = DEFAULT_PREFS, onSources }) {
  const [data, setData] = useState(null);
  const [error, setError] = useState(null);
  const [shown, setShown] = useState(PAGE);
  const key = teams.join(",");
  // Headlines are translated only once they are about to be shown (and cached
  // here per text), so a metered translation quota isn't spent on hidden stories.
  const [translations, setTranslations] = useState({});
  const [translationFailed, setTranslationFailed] = useState(false);
  const asked = useRef(new Set());
  const items = data ? applyPrefs(data.items, prefs) : [];
  const visible = items.slice(0, shown);
  const wanted = visible.filter((a) => a.lang !== "en").map((a) => `${a.lang}|${a.title}`);

  useEffect(() => {
    const controller = new AbortController();
    if (!teams.length) {
      setData({ items: [], sources: [] });
      return;
    }
    setData(null);
    setError(null);
    setShown(PAGE);
    fetch(`${API_BASE}/news/teams?teams=${encodeURIComponent(key)}`, { signal: controller.signal })
      .then((res) => res.json())
      .then((body) => {
        if (controller.signal.aborted) return;
        if (body.error && !body.items?.length) setError(body.error);
        const next = { items: body.items || [], sources: body.sources || [] };
        setData(next);
        onSources?.(next.sources);
      })
      .catch((err) => {
        if (controller.signal.aborted) return;
        console.error("Error fetching team news:", err);
        setError("Could not reach the backend");
        setData({ items: [], sources: [] });
      });
    return () => controller.abort();
    // Refetch only when the teams change, not when the parent re-renders onSources.
  }, [key]);

  useEffect(() => {
    const fresh = [...new Set(wanted)].filter((k) => !asked.current.has(k));
    const byLang = {};
    fresh.forEach((k) => {
      asked.current.add(k);
      const [lang, ...rest] = k.split("|");
      (byLang[lang] ||= []).push(rest.join("|"));
    });
    Object.entries(byLang).forEach(([lang, titles]) => {
      fetch(`${API_BASE}/news/translate`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ lang, titles }),
      })
        .then((res) => res.json())
        .then((body) => {
          const out = body.titles || [];
          if (out.length !== titles.length || out.some((t) => !t)) setTranslationFailed(true);
          setTranslations((old) => ({ ...old, ...Object.fromEntries(titles.map((t, i) => [`${lang}|${t}`, out[i] || null])) }));
        })
        .catch(() => setTranslationFailed(true));
    });
  }, [wanted.join("\n")]);

  if (error) return <ErrorNote>{error}</ErrorNote>;
  if (data === null) return <SkeletonRows rows={4} />;

  const shownArticle = (a) => {
    const t = translations[`${a.lang}|${a.title}`];
    return t ? { ...a, title: t, original_title: a.title, translated: true } : a;
  };
  return (
    <div className="flex flex-col gap-3">
      {translationFailed && <p role="status" className="text-sm text-muted">Headline translation is unavailable; read the original headline.</p>}
      {items.length === 0 ? (
        <EmptyNote>{data.items.length ? "No stories match your filters." : "No recent news found."}</EmptyNote>
      ) : (
        <div className="flex flex-col">
          {visible.map((a) => (
            <Story key={`${a.team_name}:${a.link || a.title}`} article={shownArticle(a)} showTeam={teams.length > 1} showOriginal={prefs.showOriginal} />
          ))}
        </div>
      )}
      {data.sources.length > 0 && <FeedHealth sources={data.sources} translationFailed={translationFailed} />}
      {items.length > shown && (
        <button
          type="button"
          onClick={() => setShown((n) => n + PAGE)}
          className="pressable self-start rounded-lg px-3 py-1.5 text-sm font-medium text-muted ring-1 ring-inset ring-line hover:bg-surface"
        >
          Show more ({items.length - shown})
        </button>
      )}
    </div>
  );
}
