import React from "react";
import { fireEvent, render, screen, within } from "@testing-library/react";
import { MemoryRouter, useLocation } from "react-router-dom";
import { afterEach, beforeEach, expect, it, vi } from "vitest";
import AppChrome from "./AppChrome";

const originalShow = HTMLDialogElement.prototype.showModal;
const originalClose = HTMLDialogElement.prototype.close;

beforeEach(() => {
  localStorage.clear();
  HTMLDialogElement.prototype.showModal = vi.fn(function () { this.setAttribute("open", ""); });
  HTMLDialogElement.prototype.close = vi.fn(function () { this.removeAttribute("open"); });
});
afterEach(() => {
  HTMLDialogElement.prototype.showModal = originalShow;
  HTMLDialogElement.prototype.close = originalClose;
  document.documentElement.removeAttribute("data-theme");
  document.documentElement.removeAttribute("data-transparency");
  document.documentElement.removeAttribute("data-contrast");
});

function Location() {
  return <output aria-label="Current page">{useLocation().pathname}</output>;
}

it("navigates with the documented shortcut and leaves text input shortcuts alone", () => {
  render(<MemoryRouter><AppChrome /><Location /><input aria-label="Notes" /></MemoryRouter>);
  fireEvent.keyDown(window, { code: "Digit2", altKey: true, shiftKey: true });
  expect(screen.getByLabelText("Current page")).toHaveTextContent("/feed");
  fireEvent.keyDown(screen.getByLabelText("Notes"), { code: "Digit3", altKey: true, shiftKey: true });
  expect(screen.getByLabelText("Current page")).toHaveTextContent("/feed");
});

it("persists opaque, high-contrast appearance preferences and restores focus on close", () => {
  render(<MemoryRouter><AppChrome /></MemoryRouter>);
  const settings = screen.getByRole("button", { name: "Interface settings" });
  settings.focus();
  fireEvent.click(settings);
  fireEvent.change(screen.getByLabelText("Appearance"), { target: { value: "dark" } });
  fireEvent.click(screen.getByLabelText("Reduce transparency"));
  fireEvent.click(screen.getByLabelText("Increase contrast"));
  expect(document.documentElement.dataset).toMatchObject({ theme: "dark", transparency: "reduced", contrast: "more" });
  expect(JSON.parse(localStorage.getItem("sa-appearance"))).toEqual({ theme: "dark", reduceTransparency: true, increaseContrast: true });
  fireEvent.click(screen.getByRole("button", { name: "Close" }));
  expect(settings).toHaveFocus();
});

it("switches from commands to settings without reopening an already open dialog", () => {
  render(<MemoryRouter><AppChrome /></MemoryRouter>);
  fireEvent.keyDown(window, { key: "k", ctrlKey: true });
  expect(screen.getByRole("dialog", { name: "Commands" })).toBeInTheDocument();
  fireEvent.click(within(screen.getByRole("dialog")).getByRole("button", { name: /Interface settings/ }));
  expect(screen.getByRole("dialog", { name: "Interface settings" })).toBeInTheDocument();
  expect(HTMLDialogElement.prototype.showModal).toHaveBeenCalledTimes(1);
});

it("runs an available page action through its keyboard shortcut", () => {
  const analyze = vi.fn();
  render(<MemoryRouter><AppChrome /><button data-command="Analyze clip" data-shortcut="a" onClick={analyze}>Analyze</button></MemoryRouter>);
  const button = screen.getByRole("button", { name: "Analyze", exact: true });
  vi.spyOn(button, "getClientRects").mockReturnValue([{ width: 100, height: 44 }]);
  fireEvent.keyDown(window, { code: "KeyA", altKey: true, shiftKey: true });
  expect(analyze).toHaveBeenCalledOnce();
  button.disabled = true;
  fireEvent.keyDown(window, { code: "KeyA", altKey: true, shiftKey: true });
  expect(analyze).toHaveBeenCalledOnce();
});
