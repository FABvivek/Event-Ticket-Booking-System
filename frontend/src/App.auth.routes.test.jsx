import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import App from "./App";

function makeJwt(payload) {
  const header = btoa(JSON.stringify({ alg: "HS256", typ: "JWT" }));
  const body = btoa(JSON.stringify(payload));
  return `${header}.${body}.fakesig`;
}

function jsonResponse(data, status = 200) {
  return Promise.resolve({
    ok: status >= 200 && status < 300,
    status,
    json: () => Promise.resolve(data),
  });
}

describe("Auth pages and protected routes", () => {
  beforeEach(() => {
    localStorage.clear();
    globalThis.fetch = vi.fn();
  });

  afterEach(() => {
    vi.restoreAllMocks();
  });

  it("redirects unauthenticated visitors on protected routes to /login", async () => {
    window.history.pushState({}, "", "/bookings");

    render(<App />);

    expect(
      await screen.findByRole("button", { name: /sign in/i })
    ).toBeInTheDocument();
    expect(window.location.pathname).toBe("/login");
    expect(globalThis.fetch).not.toHaveBeenCalled();
  });

  it("renders dedicated /register and /login pages via URL and navigation", async () => {
    const user = userEvent.setup();
    window.history.pushState({}, "", "/register");

    render(<App />);

    expect(
      await screen.findByRole("button", { name: /create account/i })
    ).toBeInTheDocument();
    expect(window.location.pathname).toBe("/register");

    await user.click(screen.getByRole("button", { name: /^login$/i }));
    expect(
      await screen.findByRole("button", { name: /sign in/i })
    ).toBeInTheDocument();
    expect(window.location.pathname).toBe("/login");

    await user.click(screen.getByRole("button", { name: /^register$/i }));
    expect(
      await screen.findByRole("button", { name: /create account/i })
    ).toBeInTheDocument();
    expect(window.location.pathname).toBe("/register");
  });

  it("shows server validation errors on /register and redirects to /login on logout", async () => {
    const user = userEvent.setup();
    const userToken = makeJwt({ sub: "2", role: "user", exp: 9999999999 });

    globalThis.fetch
      .mockImplementationOnce(() =>
        jsonResponse(
          { detail: [{ msg: "String should have at least 8 characters" }] },
          422
        )
      )
      .mockImplementationOnce(() =>
        jsonResponse({ access_token: userToken, token_type: "bearer" }, 200)
      )
      .mockImplementationOnce(() => jsonResponse([], 200));

    window.history.pushState({}, "", "/register");
    render(<App />);

    await user.type(screen.getByLabelText(/email/i), "alice@example.com");
    await user.type(screen.getByLabelText(/password/i), "12345678");
    await user.click(screen.getByRole("button", { name: /create account/i }));

    expect(
      await screen.findByText(/string should have at least 8 characters/i)
    ).toBeInTheDocument();

    await user.click(screen.getByRole("button", { name: /^login$/i }));
    await user.click(screen.getByRole("button", { name: /sign in/i }));

    await waitFor(() => {
      expect(window.location.pathname).toBe("/");
    });
    expect(
      await screen.findByText(/no upcoming events/i)
    ).toBeInTheDocument();

    await user.click(screen.getByRole("button", { name: /log out/i }));
    await waitFor(() => {
      expect(window.location.pathname).toBe("/login");
    });
  });
});
