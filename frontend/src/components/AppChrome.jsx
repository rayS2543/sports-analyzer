import React, { useEffect, useRef, useState } from "react";
import { Link, NavLink, useLocation, useNavigate } from "react-router-dom";
import TeamBadge from "./TeamBadge";
import { useFavorites } from "../favorites";

const destinations = [
  { to: "/", label: "Matches", icon: "matches" },
  { to: "/feed", label: "Your news", icon: "news" },
  { to: "/elo", label: "Elo", icon: "ratings" },
  { to: "/var", label: "VAR", icon: "review" },
];

export function InterfaceIcon({ name, ...props }) {
  const paths = {
    matches: <><rect x="3" y="4" width="18" height="16" rx="3" /><path d="M12 4v16M3 8h4v8H3m18-8h-4v8h4" /><circle cx="12" cy="12" r="3" /></>,
    news: <><rect x="4" y="3" width="16" height="18" rx="3" /><path d="M8 7h8M8 11h8M8 15h3m3 0h2M8 18h8" /></>,
    ratings: <><path d="M4 20V10m8 10V4m8 16V7" /><path d="M2 20h20" /></>,
    review: <><rect x="3" y="4" width="18" height="13" rx="3" /><path d="M8 21h8m-4-4v4m-3-9 2 2 4-5" /></>,
    settings: <><path d="M4 7h16M4 17h16" /><circle cx="8" cy="7" r="3" /><circle cx="16" cy="17" r="3" /></>,
    back: <path d="m14 5-7 7 7 7" />,
    close: <path d="m6 6 12 12M6 18 18 6" />,
    command: <><path d="M9 7H6a3 3 0 1 1 3-3v16a3 3 0 1 1-3-3h12a3 3 0 1 1-3 3V4a3 3 0 1 1 3 3Z" /></>,
  };
  return <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.6" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true" {...props}>{paths[name] || paths.matches}</svg>;
}

function loadAppearance() {
  try { return JSON.parse(localStorage.getItem("sa-appearance")) || {}; } catch { return {}; }
}

export default function AppChrome({ back = false }) {
  const { favorites = [] } = useFavorites() || {};
  const navigate = useNavigate();
  const location = useLocation();
  const [panel, setPanel] = useState(null);
  const [appearance, setAppearance] = useState(loadAppearance);
  const dialog = useRef(null);
  const opener = useRef(null);
  const title = destinations.find((item) => item.to !== "/" && location.pathname.startsWith(item.to))?.label || "Matches";
  const pageActions = panel === "commands" ? [...document.querySelectorAll("[data-command]")].filter((element) => !element.disabled && element.getClientRects().length > 0) : [];

  useEffect(() => {
    const root = document.documentElement;
    root.dataset.theme = ["light", "dark"].includes(appearance.theme) ? appearance.theme : "system";
    root.dataset.transparency = appearance.reduceTransparency ? "reduced" : "system";
    root.dataset.contrast = appearance.increaseContrast ? "more" : "system";
    try { localStorage.setItem("sa-appearance", JSON.stringify(appearance)); } catch { /* Preferences still apply for this visit. */ }
  }, [appearance]);

  useEffect(() => {
    if (panel) {
      if (!dialog.current.open) {
        opener.current = document.activeElement;
        dialog.current.showModal();
      }
    }
  }, [panel]);

  useEffect(() => {
    const keydown = (event) => {
      if (event.defaultPrevented || event.repeat || event.target.closest?.("input, textarea, select, [contenteditable=true]")) return;
      if (event.altKey && event.shiftKey) {
        const index = Number(event.code.replace("Digit", "")) - 1;
        if (destinations[index]) { event.preventDefault(); navigate(destinations[index].to); }
        if (event.code === "Digit5") { event.preventDefault(); navigate("/var/checks"); }
        const action = [...document.querySelectorAll("[data-shortcut]")].find((element) => !element.disabled && element.getClientRects().length > 0 && event.code === `Key${element.dataset.shortcut.toUpperCase()}`);
        if (action) { event.preventDefault(); action.click(); }
      }
      if ((event.metaKey || event.ctrlKey) && event.key === ",") { event.preventDefault(); setPanel("settings"); }
      if ((event.metaKey || event.ctrlKey) && event.key.toLowerCase() === "k") { event.preventDefault(); setPanel("commands"); }
    };
    window.addEventListener("keydown", keydown);
    return () => window.removeEventListener("keydown", keydown);
  }, [navigate]);

  const close = () => { dialog.current?.close(); setPanel(null); opener.current?.focus(); };
  const go = (to) => { close(); navigate(to); };
  const links = (mobile = false) => destinations.map((item) => (
    <NavLink key={item.to} to={item.to} end={item.to === "/"} className={({ isActive }) => `app-nav-link ${isActive ? "is-selected" : ""}`} aria-label={mobile ? `${item.label} tab` : undefined} aria-keyshortcuts={mobile ? undefined : `Alt+Shift+${destinations.indexOf(item) + 1}`}>
      <InterfaceIcon name={item.icon} /><span>{item.label}</span>
    </NavLink>
  ));

  return <>
    <a className="skip-link" href="#main-content">Skip to content</a>
    <aside className="app-sidebar navigation-material" aria-label="Workspace">
      <Link to="/" className="app-brand"><InterfaceIcon name="matches" /><h1>Sports Analyzer</h1></Link>
      <nav aria-label="Primary" className="app-navigation">{links()}</nav>
      <div className="sidebar-following"><h2>Following</h2>
        {favorites.length ? favorites.map((team) => <Link key={`${team.league}:${team.name}`} className="sidebar-team" to={`/team/${team.league}/${encodeURIComponent(team.name)}`}><TeamBadge name={team.name} league={team.league} size="sm" /><span>{team.name}</span></Link>) : <p>Follow a club to keep it close.</p>}
      </div>
      <div className="sidebar-bottom"><button onClick={() => setPanel("commands")} aria-keyshortcuts="Meta+k Control+k"><InterfaceIcon name="command" />Commands<kbd>⌘ K</kbd></button><button onClick={() => setPanel("settings")} aria-keyshortcuts="Meta+, Control+,"><InterfaceIcon name="settings" />Settings</button></div>
    </aside>
    <header className="app-toolbar navigation-material">
      <div className="toolbar-leading">{back && <Link to="/" className="toolbar-back" aria-label="Back to Sports Analyzer"><InterfaceIcon name="back" /></Link>}<span className="toolbar-title">{title}</span></div>
      <div className="toolbar-actions"><button onClick={() => setPanel("commands")} aria-label="Open commands" title="Commands (⌘K or Ctrl+K)"><InterfaceIcon name="command" /></button><button onClick={() => setPanel("settings")} aria-label="Interface settings" title="Settings (⌘, or Ctrl+,)"><InterfaceIcon name="settings" /></button></div>
    </header>
    <nav className="app-tab-bar navigation-material" aria-label="Tabs">{links(true)}</nav>
    {panel && <dialog ref={dialog} className="interface-sheet" aria-labelledby="interface-sheet-title" onCancel={close} onClose={() => setPanel(null)}>
      <div className="sheet-heading"><h2 id="interface-sheet-title">{panel === "settings" ? "Interface settings" : "Commands"}</h2><button aria-label="Close" onClick={close}><InterfaceIcon name="close" /></button></div>
      {panel === "settings" ? <div className="sheet-content">
        <label className="settings-row"><span>Appearance</span><select value={appearance.theme || "system"} onChange={(event) => setAppearance((old) => ({ ...old, theme: event.target.value }))}><option value="system">System</option><option value="light">Light</option><option value="dark">Dark</option></select></label>
        <label className="settings-row"><span>Reduce transparency</span><input type="checkbox" checked={!!appearance.reduceTransparency} onChange={(event) => setAppearance((old) => ({ ...old, reduceTransparency: event.target.checked }))} /></label>
        <label className="settings-row"><span>Increase contrast</span><input type="checkbox" checked={!!appearance.increaseContrast} onChange={(event) => setAppearance((old) => ({ ...old, increaseContrast: event.target.checked }))} /></label>
        <p className="settings-explanation">System appearance and accessibility preferences apply automatically when your browser exposes them. These controls also let you choose an opaque, higher-contrast interface.</p>
      </div> : <div className="command-list">
        {destinations.map((item, index) => <button key={item.to} onClick={() => go(item.to)}><InterfaceIcon name={item.icon} /><span>{item.label}</span><kbd>⌥ ⇧ {index + 1}</kbd></button>)}
        <button onClick={() => go("/var/checks")}><InterfaceIcon name="review" /><span>Review checks</span><kbd>⌥ ⇧ 5</kbd></button>
        {pageActions.map((action) => <button key={action.dataset.command} onClick={() => { close(); action.click(); }}><span>{action.dataset.command}</span><kbd>⌥ ⇧ {action.dataset.shortcut.toUpperCase()}</kbd></button>)}
        <button onClick={() => setPanel("settings")}><InterfaceIcon name="settings" /><span>Interface settings</span><kbd>⌘ ,</kbd></button>
        <button onClick={() => window.location.reload()}><span>Reload data</span><kbd>⌘ R / Ctrl R</kbd></button>
      </div>}
    </dialog>}
  </>;
}
