import { render, screen } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { FavoritesProvider } from "../favorites";
import FeedPage from "./FeedPage";

function renderFeed() {
  return render(
    <MemoryRouter>
      <FavoritesProvider>
        <FeedPage />
      </FavoritesProvider>
    </MemoryRouter>
  );
}

beforeEach(() => {
  localStorage.clear();
  global.fetch = vi.fn();
});

afterEach(() => {
  vi.restoreAllMocks();
});

describe("FeedPage", () => {
  it("asks the viewer to follow a team and does not request news", () => {
    renderFeed();

    expect(screen.getByText(/Follow a team to see their news here/)).toBeInTheDocument();
    expect(screen.getByRole("link", { name: /Browse teams/ })).toHaveAttribute("href", "/");
    expect(global.fetch).not.toHaveBeenCalled();
  });

  it("loads headlines for the followed clubs", async () => {
    localStorage.setItem("sa-favorites", JSON.stringify([{ league: "PD", name: "Real Madrid CF" }]));
    global.fetch.mockResolvedValue({
      json: async () => ({ items: [{ title: "Madrid story", link: "https://example.com/m", team_name: "Real Madrid CF" }] }),
    });

    renderFeed();

    expect(await screen.findByText("Madrid story")).toBeInTheDocument();
    expect(screen.getByText("1 team")).toBeInTheDocument();
    expect(String(global.fetch.mock.calls[0][0])).toContain("/news/teams?teams=Real%20Madrid%20CF");
  });
});
