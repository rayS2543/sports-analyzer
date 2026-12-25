import { fireEvent, render, screen } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import LeagueSelector from "./LeagueSelector";

const leagues = [
  { code: "PD", name: "La Liga" },
  { code: "PL", name: "Premier League" },
];

beforeEach(() => {
  global.fetch = vi.fn();
});

afterEach(() => {
  vi.restoreAllMocks();
});

describe("LeagueSelector", () => {
  it("lists the leagues, marks the current one, and reports a click", async () => {
    const onChange = vi.fn();
    const onLeaguesLoaded = vi.fn();
    global.fetch.mockResolvedValue({ json: async () => leagues });

    render(<LeagueSelector league="PD" onChange={onChange} onLeaguesLoaded={onLeaguesLoaded} />);

    const current = await screen.findByRole("button", { name: "La Liga" });
    expect(current).toHaveAttribute("aria-current", "true");
    expect(onLeaguesLoaded).toHaveBeenCalledWith(leagues);

    fireEvent.click(screen.getByRole("button", { name: "Premier League" }));
    expect(onChange).toHaveBeenCalledWith("PL");
  });

  it("shows the backend error instead of an empty league list", async () => {
    global.fetch.mockResolvedValue({ json: async () => ({ error: "league list unavailable" }) });

    render(<LeagueSelector league="PD" onChange={() => {}} />);

    expect(await screen.findByText("league list unavailable")).toBeInTheDocument();
    expect(screen.queryByRole("button", { name: "La Liga" })).not.toBeInTheDocument();
  });
});
