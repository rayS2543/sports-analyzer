import { fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { API_BASE } from "../apiBase";

let Dashboard;

const leagues = [
  { code: "PD", name: "La Liga", country: "Spain" },
  { code: "PL", name: "Premier League", country: "England" },
];

function json(body) {
  return Promise.resolve({ json: async () => body });
}

beforeEach(async () => {
  vi.resetModules();
  global.fetch = vi.fn((url) => {
    const path = String(url);
    if (path.includes("/leagues")) return json(leagues);
    if (path.includes("/ratings")) return json({ league: "PD", window_days: 90, matches_used: 0, ratings: [] });
    return json([]);
  });
  Dashboard = (await import("./Dashboard")).default;
});

afterEach(() => {
  vi.restoreAllMocks();
});

describe("Dashboard", () => {
  it("loads the default league and reloads table, results, tips, ratings and clubs after a switch", async () => {
    render(
      <MemoryRouter>
        <Dashboard />
      </MemoryRouter>
    );

    const leagueNav = await screen.findByRole("navigation", { name: "Choose league" });
    expect(within(leagueNav).getByRole("button", { name: "La Liga" })).toHaveAttribute("aria-current", "true");
    await waitFor(() => {
      const urls = global.fetch.mock.calls.map((call) => String(call[0]));
      expect(urls).toEqual(expect.arrayContaining([
        `${API_BASE}/standings?league=PD`,
        `${API_BASE}/matches?league=PD`,
        `${API_BASE}/predictions?league=PD`,
        `${API_BASE}/ratings?league=PD`,
        `${API_BASE}/teams?league=PD`,
      ]));
    });

    fireEvent.click(within(leagueNav).getByRole("button", { name: "Premier League" }));

    expect(await screen.findByRole("heading", { name: "Premier League" })).toBeInTheDocument();
    await waitFor(() => {
      const urls = global.fetch.mock.calls.map((call) => String(call[0]));
      expect(urls).toEqual(expect.arrayContaining([
        `${API_BASE}/standings?league=PL`,
        `${API_BASE}/matches?league=PL`,
        `${API_BASE}/predictions?league=PL`,
        `${API_BASE}/ratings?league=PL`,
        `${API_BASE}/teams?league=PL`,
      ]));
    });
    expect(screen.getByRole("link", { name: /open elo ratings/i })).toHaveAttribute("href", "/elo?league=PL");
  });
});
