import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter, Route, Routes } from "react-router-dom";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { API_BASE } from "../apiBase";
import { encodeMatchId } from "../matchId";
import MatchDetailPage from "./MatchDetailPage";

vi.mock("./MatchPitch", () => ({
  default: ({ shots }) => <div data-testid="shot-map">{shots?.length ?? 0} shots</div>,
  FormationPitch: ({ team }) => <div data-testid="formation">{team.team_name} pitch</div>,
}));

vi.mock("./KeeperView", () => ({
  default: () => <div data-testid="keeper-view">keepers</div>,
}));

vi.mock("./NewsList", () => ({
  default: ({ query }) => <div>News for {query}</div>,
}));

const MATCH = { league: "PD", date: "2026-09-20", home: "Barcelona", away: "Getafe" };
const PATH = `/match/${encodeMatchId(MATCH)}`;

const player = (id, name, extra = {}) => ({
  id,
  name,
  number: id,
  position: "MF",
  captain: false,
  pitch_position: { x: 0.4, y: 0.5 },
  rating: 7.1,
  minutes: 90,
  goals: 0,
  assists: 0,
  yellow_cards: 0,
  red_cards: 0,
  ...extra,
});

const xi = (prefix) => Array.from({ length: 11 }, (_, i) => player(i + 1, `${prefix} ${i + 1}`));

const available = {
  available: true,
  shots: [{ id: 1 }],
  home: { team_name: "Barcelona", formation: "4-3-3", starters: xi("Home"), bench: [player(20, "Home sub", { pitch_position: null })] },
  away: { team_name: "Getafe", formation: "5-4-1", starters: xi("Away"), bench: [] },
};

function renderMatch(path = PATH) {
  return render(
    <MemoryRouter initialEntries={[path]}>
      <Routes>
        <Route path="/match/:id" element={<MatchDetailPage />} />
      </Routes>
    </MemoryRouter>
  );
}

beforeEach(() => {
  global.fetch = vi.fn();
});

afterEach(() => {
  vi.restoreAllMocks();
});

describe("MatchDetailPage", () => {
  it("loads the decoded fixture and shows the starting formation", async () => {
    global.fetch.mockResolvedValue({ json: async () => available });
    renderMatch();

    expect(await screen.findByTestId("formation")).toHaveTextContent("Barcelona pitch");
    expect(screen.getByTestId("shot-map")).toHaveTextContent("1 shots");
    expect(screen.getByTestId("keeper-view")).toBeInTheDocument();
    expect(screen.getByText("News for Barcelona vs Getafe")).toBeInTheDocument();
    expect(screen.getByRole("link", { name: /Review in VAR/ })).toHaveAttribute("href", "/var?league=PD&date=2026-09-20");

    const url = String(global.fetch.mock.calls[0][0]);
    expect(url.startsWith(`${API_BASE}/matches/detail?`)).toBe(true);
    const query = new URL(url).searchParams;
    expect(Object.fromEntries(query)).toEqual(MATCH);
  });

  it("lists the XI when pitch positions are missing and expands a player profile", async () => {
    const user = userEvent.setup();
    const listed = {
      ...available,
      home: {
        ...available.home,
        starters: available.home.starters.map((p, i) => (i === 0 ? { ...p, pitch_position: null, profile_id: 99, goals: 2 } : p)),
      },
    };
    global.fetch.mockResolvedValue({ json: async () => listed });
    renderMatch();

    expect(await screen.findByText("Pitch positions unavailable. Starting XI listed below.")).toBeInTheDocument();
    expect(screen.queryByTestId("formation")).not.toBeInTheDocument();
    await user.click(screen.getByRole("button", { name: /Home 1.*2 goals/ }));
    expect(screen.getByText("2 goals")).toBeInTheDocument();
    expect(screen.getByRole("link", { name: /Full profile/ })).toHaveAttribute("href", "/player/99");
  });

  it("shows the API reason when the lineup is unpublished and the fetch error otherwise", async () => {
    global.fetch.mockResolvedValue({
      json: async () => ({ available: false, reason: "Lineup not published for this fixture yet.", shots: [] }),
    });
    const unpublished = renderMatch();
    expect(await screen.findByText("Lineup not published for this fixture yet.")).toBeInTheDocument();
    expect(screen.getByText("Shot map not available for this match yet.")).toBeInTheDocument();
    expect(screen.queryByTestId("keeper-view")).not.toBeInTheDocument();
    unpublished.unmount();

    global.fetch.mockResolvedValue({ json: async () => ({ error: "FotMob is down" }) });
    const failed = renderMatch();
    expect(await screen.findAllByRole("alert")).toHaveLength(2);
    expect(screen.getAllByText("FotMob is down")).toHaveLength(2);
    failed.unmount();

    vi.spyOn(console, "error").mockImplementation(() => {});
    global.fetch.mockRejectedValue(new Error("offline"));
    renderMatch();
    expect(await screen.findAllByText("Could not reach the backend")).toHaveLength(2);
  });
});
