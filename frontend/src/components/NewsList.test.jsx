import { render, screen } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { API_BASE } from "../apiBase";
import NewsList from "./NewsList";

beforeEach(() => {
  global.fetch = vi.fn();
});

afterEach(() => {
  vi.restoreAllMocks();
});

describe("NewsList", () => {
  it("asks for the encoded query and lists each headline with its source", async () => {
    fetch.mockResolvedValue({
      json: async () => ({
        items: [
          { title: "Yamal scores", link: "https://example.com/yamal", source: "Paper" },
          { title: "No source line", link: "https://example.com/plain" },
        ],
      }),
    });

    render(<NewsList query="Lamine Yamal" />);

    expect(await screen.findByRole("link", { name: /Yamal scores/ })).toHaveAttribute("href", "https://example.com/yamal");
    expect(screen.getByText("Paper")).toBeInTheDocument();
    expect(screen.getByRole("link", { name: /No source line/ })).toHaveAttribute("href", "https://example.com/plain");
    expect(fetch).toHaveBeenCalledWith(`${API_BASE}/news?query=${encodeURIComponent("Lamine Yamal")}`);
  });

  it("shows an empty note when the feed fails or returns no items", async () => {
    vi.spyOn(console, "error").mockImplementation(() => {});
    fetch.mockRejectedValueOnce(new Error("offline"));
    const failed = render(<NewsList query="Barcelona" />);
    expect(await screen.findByText("No headlines found.")).toBeInTheDocument();
    failed.unmount();

    fetch.mockResolvedValueOnce({ json: async () => ({ items: [] }) });
    render(<NewsList query="Barcelona" />);
    expect(await screen.findByText("No headlines found.")).toBeInTheDocument();
  });
});
