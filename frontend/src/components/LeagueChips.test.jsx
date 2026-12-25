import { fireEvent, render, screen } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import LeagueChips from "./LeagueChips";

const leagues = [
  { code: "PD", name: "La Liga" },
  { code: "PL", name: "Premier League" },
];

beforeEach(() => {
  global.fetch = vi.fn().mockResolvedValue({ json: async () => leagues });
});

afterEach(() => {
  vi.restoreAllMocks();
});

describe("LeagueChips", () => {
  it("treats an empty selection as every league, then toggles one league on and off", async () => {
    const onChange = vi.fn();
    const { rerender } = render(<LeagueChips selected={[]} onChange={onChange} />);

    expect(await screen.findByRole("button", { name: "La Liga" })).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "All" })).toHaveAttribute("aria-pressed", "true");

    fireEvent.click(screen.getByRole("button", { name: "Premier League" }));
    expect(onChange).toHaveBeenCalledWith(["PL"]);

    rerender(<LeagueChips selected={["PL"]} onChange={onChange} />);
    expect(screen.getByRole("button", { name: "All" })).toHaveAttribute("aria-pressed", "false");
    expect(screen.getByRole("button", { name: "Premier League" })).toHaveAttribute("aria-pressed", "true");

    fireEvent.click(screen.getByRole("button", { name: "Premier League" }));
    expect(onChange).toHaveBeenLastCalledWith([]);

    fireEvent.click(screen.getByRole("button", { name: "All" }));
    expect(onChange).toHaveBeenLastCalledWith([]);
  });
});
