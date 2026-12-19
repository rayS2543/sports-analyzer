import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import ClipPreview from "./ClipPreview";

const CLIP = {
  id: "46338651",
  title: "Barcelona vs. Getafe",
  duration_seconds: 74,
  source_url: "https://espnmedia-cdn.akamaized.net/espn/media/clip.mp4",
  page_url: "https://www.espn.com/video/clip?id=46338651",
};

beforeEach(() => {
  HTMLMediaElement.prototype.play = vi.fn().mockResolvedValue();
  HTMLMediaElement.prototype.pause = vi.fn();
});

afterEach(() => {
  vi.restoreAllMocks();
});

describe("ClipPreview", () => {
  it("refuses to pretend a page-only clip can be previewed, and still lets the window be analysed", async () => {
    const user = userEvent.setup();
    const onAnalyze = vi.fn();
    render(<ClipPreview clip={{ ...CLIP, source_url: null }} windows={[]} onAnalyze={onAnalyze} onOpenWindow={vi.fn()} />);

    expect(screen.getByText(/can.t be previewed here/)).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Play preview" })).toBeDisabled();
    await user.click(screen.getByRole("button", { name: "Analyze these seconds" }));
    expect(onAnalyze).toHaveBeenCalledWith({ start: 0, end: 2 });
  });

  it("sends the seconds around the paused moment and reopens a window already analysed", async () => {
    const user = userEvent.setup();
    const onAnalyze = vi.fn();
    const onOpenWindow = vi.fn();
    const windows = [{ key: "12.0-17.0", start: 12, end: 17, status: "done" }];
    render(<ClipPreview clip={CLIP} windows={windows} onAnalyze={onAnalyze} onOpenWindow={onOpenWindow} />);

    await user.click(screen.getByRole("button", { name: "Analyze these seconds" }));
    expect(onAnalyze).toHaveBeenCalledWith({ start: 0, end: 2 });

    await user.click(screen.getByRole("button", { name: /0:12/ }));
    expect(onOpenWindow).toHaveBeenCalledWith(windows[0]);
  });

  it("will not grow the analysis window past 10 seconds", async () => {
    const user = userEvent.setup();
    render(<ClipPreview clip={CLIP} windows={[]} onAnalyze={vi.fn()} onOpenWindow={vi.fn()} />);

    const moreBefore = screen.getByRole("button", { name: "Before the moment: more" });
    for (let i = 0; i < 12; i += 1) await user.click(moreBefore);
    expect(screen.getByText("8.0 s")).toBeInTheDocument();
    expect(moreBefore).toBeDisabled();
    expect(screen.getByRole("button", { name: "After the moment: more" })).toBeDisabled();
  });
});
