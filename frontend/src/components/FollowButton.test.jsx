import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, beforeEach, describe, expect, it } from "vitest";
import { FavoritesProvider } from "../favorites";
import FollowButton from "./FollowButton";

function renderFollow(league, name) {
  return render(
    <FavoritesProvider>
      <FollowButton league={league} name={name} />
    </FavoritesProvider>
  );
}

beforeEach(() => {
  localStorage.clear();
});

afterEach(() => {
  localStorage.clear();
});

describe("FollowButton", () => {
  it("follows and unfollows one club without changing the same name in another league", async () => {
    const user = userEvent.setup();
    const first = renderFollow("PD", "Valencia CF");

    const follow = screen.getByRole("button", { name: "Follow" });
    expect(follow).toHaveAttribute("aria-pressed", "false");
    await user.click(follow);
    expect(screen.getByRole("button", { name: "Following" })).toHaveAttribute("aria-pressed", "true");
    expect(JSON.parse(localStorage.getItem("sa-favorites"))).toEqual([{ league: "PD", name: "Valencia CF" }]);
    first.unmount();

    renderFollow("PL", "Valencia CF");
    expect(screen.getByRole("button", { name: "Follow" })).toHaveAttribute("aria-pressed", "false");
  });

  it("shows a stored follow after the page is opened again", async () => {
    const user = userEvent.setup();
    localStorage.setItem("sa-favorites", JSON.stringify([{ league: "PD", name: "Valencia CF" }]));
    renderFollow("PD", "Valencia CF");

    const following = screen.getByRole("button", { name: "Following" });
    expect(following).toHaveAttribute("aria-pressed", "true");
    await user.click(following);
    expect(screen.getByRole("button", { name: "Follow" })).toHaveAttribute("aria-pressed", "false");
    expect(JSON.parse(localStorage.getItem("sa-favorites"))).toEqual([]);
  });
});
