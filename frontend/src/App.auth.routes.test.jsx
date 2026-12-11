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

  it("loads bookings automatically when reloading directly on /bookings", async () => {
    const userToken = makeJwt({ sub: "2", role: "user", exp: 9999999999 });
    localStorage.setItem("access_token", userToken);
    window.history.pushState({}, "", "/bookings");

    const myBookings = [
      {
        id: 12,
        user_id: 2,
        event_id: 4,
        event_name: "Python Summit 2027 (Updated)",
        event_starts_at: "2027-05-16T00:30:00Z",
        tickets: 13,
        total_price: "779.87",
        booked_at: "2026-12-11T08:24:45Z",
        status: "confirmed",
      },
    ];

    globalThis.fetch.mockImplementation((url) => {
      if (url === "/api/bookings/me") {
        return jsonResponse(myBookings, 200);
      }
      return jsonResponse([], 200);
    });

    render(<App />);

    expect(
      await screen.findByText("Python Summit 2027 (Updated)")
    ).toBeInTheDocument();
    expect(globalThis.fetch).toHaveBeenCalledWith(
      "/api/bookings/me",
      expect.objectContaining({
        headers: expect.objectContaining({
          Authorization: `Bearer ${userToken}`,
        }),
      })
    );
  });
});
