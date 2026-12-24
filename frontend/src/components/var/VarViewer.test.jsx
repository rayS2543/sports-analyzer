import { fireEvent, render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import axios from "axios";
import VarViewer from "./VarViewer";

vi.mock("axios");
vi.mock("./PitchScene", () => ({
  default: () => <div data-testid="pitch-scene" />,
}));
vi.mock("./VideoOverlay", () => ({
  default: () => <div data-testid="video-overlay" />,
}));
vi.mock("./FoulReview", () => ({
  default: () => <div>foul review</div>,
}));

const player = (track_id, extra = {}) => ({
  track_id,
  role: "player",
  team: "A",
  x: 40,
  y: 30,
  ...extra,
});

const frame = (t, shot, players, ok = true) => ({
  t,
  shot,
  calibration: { ok },
  ball: null,
  players,
});

function analysis(frames) {
  return {
    window: { start: 1, end: 3 },
    pitch: { length_m: 105, width_m: 68 },
    video: { duration_seconds: 4, width: 1280, height: 720, sampled_fps: 5 },
    teams: { A: { color: "#c8102e" }, B: { color: "#1d3c8f" } },
    shots: [
      { id: 0, start: 1, end: 2, usable: true },
      { id: 1, start: 2, end: 3, usable: true },
    ],
    frames,
    events: [],
  };
}

beforeEach(() => {
  axios.get.mockImplementation((url) => {
    if (String(url).includes("/var/review")) return Promise.resolve({ data: { reviews: [], message: "No pass." } });
    if (String(url).includes("/var/official")) return Promise.resolve({ data: { events: [] } });
    return Promise.reject(new Error(`unexpected ${url}`));
  });
  axios.post.mockResolvedValue({ data: {} });
  HTMLMediaElement.prototype.play = () => Promise.resolve();
  HTMLMediaElement.prototype.pause = () => {};
});

afterEach(() => {
  vi.restoreAllMocks();
});

describe("VarViewer selection across a cut", () => {
  it("drops a track-id pick after the cut and keeps a re-identified player", async () => {
    const user = userEvent.setup();
    const bare = analysis([
      frame(1, 0, [player(7)]),
      frame(2, 1, [player(7)]),
    ]);
    const first = render(<VarViewer analysis={bare} clipId="1" league="PD" event="1" />);
    await user.click(await screen.findByRole("tab", { name: "Manual check" }));
    await user.click(screen.getByRole("button", { name: "Player ID 7, Team A" }));
    expect(screen.getByRole("button", { name: "Check offside" })).toBeEnabled();

    fireEvent.change(screen.getByRole("slider", { name: "Clip time" }), { target: { value: "2" } });
    expect(await screen.findByText("Pick the attacker to check.")).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Check offside" })).toBeDisabled();
    first.unmount();

    const linked = analysis([
      frame(1, 0, [player(7, { global_id: 11 })]),
      frame(2, 1, [player(4, { global_id: 11 })]),
    ]);
    render(<VarViewer analysis={linked} clipId="1" league="PD" event="1" />);
    await user.click(await screen.findByRole("tab", { name: "Manual check" }));
    await user.click(screen.getByRole("button", { name: "Player ID 11, Team A" }));
    fireEvent.change(screen.getByRole("slider", { name: "Clip time" }), { target: { value: "2" } });
    expect(screen.getByRole("button", { name: "Player ID 11, Team A" })).toHaveAttribute("aria-pressed", "true");
    expect(screen.getByRole("button", { name: "Check offside" })).toBeEnabled();
  });

  it("will not assess an uncalibrated frame", async () => {
    const user = userEvent.setup();
    render(
      <VarViewer
        analysis={analysis([frame(1, 0, [player(7)]), frame(2, 1, [player(7)], false)])}
        clipId="1"
        league="PD"
        event="1"
      />
    );
    await user.click(await screen.findByRole("tab", { name: "Manual check" }));
    fireEvent.change(screen.getByRole("slider", { name: "Clip time" }), { target: { value: "2" } });
    expect(await screen.findByText("Move to a calibrated frame first. Uncalibrated frames can't be assessed.")).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Check offside" })).toBeDisabled();
  });
});
