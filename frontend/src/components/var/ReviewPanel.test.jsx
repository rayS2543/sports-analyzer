import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it, vi } from "vitest";
import ReviewPanel from "./ReviewPanel";

const review = {
  event: { t: 13.2, team: "A", reason: "ball left #5", confidence: 0.72 },
  key: { attacker_track_id: 10, verdict: "offside" },
  candidates: [
    { track_id: 8, verdict: "onside", margin_m: -4.2 },
    { track_id: 10, verdict: "offside", margin_m: 0.35 },
    { track_id: 9, verdict: "inconclusive", margin_m: null },
  ],
};

describe("ReviewPanel", () => {
  it("offers a manual check when automatic review fails or finds no pass", async () => {
    const user = userEvent.setup();
    const onManual = vi.fn();
    const { rerender } = render(
      <ReviewPanel state={{ status: "error", error: "no analysed frames" }} active={{}} onOpen={vi.fn()} onCandidate={vi.fn()} labelFor={String} onManual={onManual} />
    );
    expect(screen.getByText("Automatic review isn't available: no analysed frames")).toBeInTheDocument();
    await user.click(screen.getByRole("button", { name: "Check a moment yourself" }));
    expect(onManual).toHaveBeenCalledTimes(1);

    rerender(
      <ReviewPanel state={{ status: "ready", reviews: [], message: "No pass was detected automatically in this window; pick the moment manually." }} active={{}} onOpen={vi.fn()} onCandidate={vi.fn()} labelFor={String} onManual={onManual} />
    );
    expect(screen.getByText("No pass was detected automatically in this window; pick the moment manually.")).toBeInTheDocument();
  });

  it("lists attackers from most offside to least, including a missing margin", () => {
    render(
      <ReviewPanel
        state={{ status: "ready", reviews: [review] }}
        active={{ review: 0, attacker: 10 }}
        onOpen={vi.fn()}
        onCandidate={vi.fn()}
        labelFor={(id) => `Player ${id}`}
        onManual={vi.fn()}
      />
    );

    const names = screen.getAllByRole("button", { pressed: undefined }).map((button) => button.textContent);
    const attackers = names.filter((text) => text.includes("Player "));
    expect(attackers[0]).toMatch(/Player 10/);
    expect(attackers[1]).toMatch(/Player 8/);
    expect(attackers[2]).toMatch(/Player 9/);
    expect(screen.getByText("most advanced")).toBeInTheDocument();
    expect(screen.getByText("no margin")).toBeInTheDocument();
    expect(screen.getByText("+0.35 m")).toBeInTheDocument();
    expect(screen.getByText("−4.20 m")).toBeInTheDocument();
  });
});
