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

describe("Auth and Events frontend flows", () => {
  beforeEach(() => {
    localStorage.clear();
    globalThis.fetch = vi.fn();
  });

  afterEach(() => {
    vi.restoreAllMocks();
  });

  it("allows a user to register and shows duplicate-email errors", async () => {
    const user = userEvent.setup();
    globalThis.fetch
      .mockImplementationOnce(() =>
        jsonResponse(
          { id: 1, email: "alice@example.com", role: "user" },
          201
        )
      )
      .mockImplementationOnce(() =>
        jsonResponse({ detail: "Email already registered" }, 409)
      );

    render(<App />);

    await user.click(screen.getByRole("button", { name: /^register$/i }));
    await user.type(screen.getByLabelText(/email/i), "alice@example.com");
    await user.type(screen.getByLabelText(/password/i), "StrongPassword123");
    await user.click(screen.getByRole("button", { name: /create account/i }));

    await waitFor(() => {
      expect(globalThis.fetch).toHaveBeenCalledWith(
        "/api/auth/register",
        expect.objectContaining({
          method: "POST",
          body: JSON.stringify({
            email: "alice@example.com",
            password: "StrongPassword123",
          }),
        })
      );
    });
    expect(
      await screen.findByText(/account created|registered/i)
    ).toBeInTheDocument();

    await user.click(screen.getByRole("button", { name: /^register$/i }));
    await user.clear(screen.getByLabelText(/email/i));
    await user.type(screen.getByLabelText(/email/i), "alice@example.com");
    await user.clear(screen.getByLabelText(/password/i));
    await user.type(screen.getByLabelText(/password/i), "StrongPassword123");
    await user.click(screen.getByRole("button", { name: /create account/i }));

    expect(
      await screen.findByText(/email already registered/i)
    ).toBeInTheDocument();
  });

  it("shows 401 error when login credentials are invalid", async () => {
    const user = userEvent.setup();
    globalThis.fetch.mockImplementationOnce(() =>
      jsonResponse({ detail: "Invalid email or password" }, 401)
    );

    render(<App />);

    await user.type(screen.getByLabelText(/email/i), "wrong@example.com");
    await user.type(screen.getByLabelText(/password/i), "WrongPassword123");
    await user.click(screen.getByRole("button", { name: /sign in/i }));

    expect(
      await screen.findByText(/invalid email or password/i)
    ).toBeInTheDocument();
  });

  it("logs in a normal user, lists upcoming events, hides admin form, and logs out", async () => {
    const user = userEvent.setup();
    const userToken = makeJwt({ sub: "2", role: "user", exp: 9999999999 });
    const upcomingEvents = [
      {
        id: 10,
        event_code: "EVT-001",
        name: "Python Summit",
        venue: "Grand Hall",
        category: "Conference",
        starts_at: "2027-05-15T18:30:00Z",
        ticket_price: "49.99",
        seats_available: 150,
      },
    ];

    globalThis.fetch
      .mockImplementationOnce(() =>
        jsonResponse({ access_token: userToken, token_type: "bearer" }, 200)
      )
      .mockImplementationOnce(() => jsonResponse(upcomingEvents, 200));

    render(<App />);

    await user.type(screen.getByLabelText(/email/i), "user@example.com");
    await user.type(screen.getByLabelText(/password/i), "StrongPassword123");
    await user.click(screen.getByRole("button", { name: /sign in/i }));

    expect(await screen.findByText("Python Summit")).toBeInTheDocument();
    expect(screen.getByText(/EVT-001/)).toBeInTheDocument();
    expect(screen.getByText(/Grand Hall/)).toBeInTheDocument();
    expect(screen.getByText(/49\.99/)).toBeInTheDocument();
    expect(screen.getByText(/150/)).toBeInTheDocument();

    expect(globalThis.fetch).toHaveBeenNthCalledWith(
      2,
      "/api/events",
      expect.objectContaining({
        headers: expect.objectContaining({
          Authorization: `Bearer ${userToken}`,
        }),
      })
    );

    expect(
      screen.queryByRole("heading", { name: /create event/i })
    ).not.toBeInTheDocument();

    await user.click(screen.getByRole("button", { name: /log out/i }));
    expect(
      await screen.findByRole("button", { name: /sign in/i })
    ).toBeInTheDocument();
  });

  it("shows empty state when no upcoming events exist", async () => {
    const user = userEvent.setup();
    const userToken = makeJwt({ sub: "2", role: "user", exp: 9999999999 });

    globalThis.fetch
      .mockImplementationOnce(() =>
        jsonResponse({ access_token: userToken, token_type: "bearer" }, 200)
      )
      .mockImplementationOnce(() => jsonResponse([], 200));

    render(<App />);

    await user.type(screen.getByLabelText(/email/i), "user@example.com");
    await user.type(screen.getByLabelText(/password/i), "StrongPassword123");
    await user.click(screen.getByRole("button", { name: /sign in/i }));

    expect(
      await screen.findByText(/no upcoming events/i)
    ).toBeInTheDocument();
  });

  it("allows an admin to create an event and shows duplicate event_code errors", async () => {
    const user = userEvent.setup();
    const adminToken = makeJwt({ sub: "1", role: "admin", exp: 9999999999 });
    const createdEvent = {
      id: 22,
      event_code: "CONF-2027",
      name: "React Conf",
      venue: "Main Arena",
      category: "Tech",
      starts_at: "2027-07-20T14:00:00.000Z",
      ticket_price: "75.00",
      seats_available: 300,
    };

    globalThis.fetch
      .mockImplementationOnce(() =>
        jsonResponse({ access_token: adminToken, token_type: "bearer" }, 200)
      )
      .mockImplementationOnce(() => jsonResponse([], 200))
      .mockImplementationOnce(() => jsonResponse(createdEvent, 201))
      .mockImplementationOnce(() => jsonResponse([createdEvent], 200))
      .mockImplementationOnce(() =>
        jsonResponse(
          { detail: "Event with event_code 'CONF-2027' already exists" },
          409
        )
      );

    render(<App />);

    await user.type(screen.getByLabelText(/email/i), "admin@example.com");
    await user.type(screen.getByLabelText(/password/i), "AdminPassword123");
    await user.click(screen.getByRole("button", { name: /sign in/i }));

    expect(
      await screen.findByRole("heading", { name: /create event/i })
    ).toBeInTheDocument();

    await user.type(screen.getByLabelText(/event code/i), "CONF-2027");
    await user.type(screen.getByLabelText(/^name$/i), "React Conf");
    await user.type(screen.getByLabelText(/venue/i), "Main Arena");
    await user.type(screen.getByLabelText(/category/i), "Tech");
    await user.type(screen.getByLabelText(/starts at/i), "2027-07-20T14:00");
    await user.type(screen.getByLabelText(/ticket price/i), "75.00");
    await user.type(screen.getByLabelText(/seats available/i), "300");
    await user.click(screen.getByRole("button", { name: /create event/i }));

    await waitFor(() => {
      expect(globalThis.fetch).toHaveBeenCalledWith(
        "/api/events",
        expect.objectContaining({
          method: "POST",
          headers: expect.objectContaining({
            Authorization: `Bearer ${adminToken}`,
          }),
        })
      );
    });

    const postCall = globalThis.fetch.mock.calls.find(
      ([url, opts]) => url === "/api/events" && opts?.method === "POST"
    );
    const sentBody = JSON.parse(postCall[1].body);
    expect(sentBody.starts_at).toMatch(/(Z|[+-]\d{2}:\d{2})$/);
    expect(sentBody.seats_available).toBe(300);

    expect(await screen.findByText("React Conf")).toBeInTheDocument();

    await user.type(screen.getByLabelText(/event code/i), "CONF-2027");
    await user.type(screen.getByLabelText(/^name$/i), "React Conf");
    await user.type(screen.getByLabelText(/venue/i), "Main Arena");
    await user.type(screen.getByLabelText(/category/i), "Tech");
    await user.type(screen.getByLabelText(/starts at/i), "2027-07-20T14:00");
    await user.type(screen.getByLabelText(/ticket price/i), "75.00");
    await user.type(screen.getByLabelText(/seats available/i), "300");
    await user.click(screen.getByRole("button", { name: /create event/i }));

    expect(
      await screen.findByText(/already exists/i)
    ).toBeInTheDocument();
  });

  it("toggles password visibility with the eye button while typing", async () => {
    const user = userEvent.setup();
    render(<App />);

    const passwordInput = screen.getByLabelText(/password/i);
    expect(passwordInput).toHaveAttribute("type", "password");

    await user.type(passwordInput, "SecretPass123");

    const showButton = screen.getByRole("button", { name: /show secret/i });
    expect(showButton).toHaveAttribute("aria-pressed", "false");

    await user.click(showButton);
    expect(passwordInput).toHaveAttribute("type", "text");
    expect(passwordInput).toHaveValue("SecretPass123");

    const hideButton = screen.getByRole("button", { name: /hide secret/i });
    expect(hideButton).toHaveAttribute("aria-pressed", "true");

    await user.click(hideButton);
    expect(passwordInput).toHaveAttribute("type", "password");
  });

  it("shows event ID and hides edit and delete buttons for normal users", async () => {
    const user = userEvent.setup();
    const userToken = makeJwt({ sub: "2", role: "user", exp: 9999999999 });
    const upcomingEvents = [
      {
        id: 10,
        event_code: "EVT-001",
        name: "Python Summit",
        venue: "Grand Hall",
        category: "Conference",
        starts_at: "2027-05-15T18:30:00Z",
        ticket_price: "49.99",
        seats_available: 150,
      },
    ];

    globalThis.fetch
      .mockImplementationOnce(() =>
        jsonResponse({ access_token: userToken, token_type: "bearer" }, 200)
      )
      .mockImplementationOnce(() => jsonResponse(upcomingEvents, 200));

    render(<App />);

    await user.type(screen.getByLabelText(/email/i), "user@example.com");
    await user.type(screen.getByLabelText(/password/i), "StrongPassword123");
    await user.click(screen.getByRole("button", { name: /sign in/i }));

    expect(await screen.findByText(/#10/)).toBeInTheDocument();
    expect(
      screen.queryByRole("button", { name: /edit/i })
    ).not.toBeInTheDocument();
    expect(
      screen.queryByRole("button", { name: /delete/i })
    ).not.toBeInTheDocument();
  });

  it("allows an admin to edit an event via PUT /api/events/{id}", async () => {
    const user = userEvent.setup();
    const adminToken = makeJwt({ sub: "1", role: "admin", exp: 9999999999 });
    const originalEvent = {
      id: 10,
      event_code: "EVT-001",
      name: "Python Summit",
      venue: "Grand Hall",
      category: "Conference",
      starts_at: "2027-05-15T18:30:00Z",
      ticket_price: "49.99",
      seats_available: 150,
    };
    const updatedEvent = {
      ...originalEvent,
      name: "Python Summit Updated",
    };

    globalThis.fetch
      .mockImplementationOnce(() =>
        jsonResponse({ access_token: adminToken, token_type: "bearer" }, 200)
      )
      .mockImplementationOnce(() => jsonResponse([originalEvent], 200))
      .mockImplementationOnce(() => jsonResponse(updatedEvent, 200))
      .mockImplementationOnce(() => jsonResponse([updatedEvent], 200));

    render(<App />);

    await user.type(screen.getByLabelText(/email/i), "admin@example.com");
    await user.type(screen.getByLabelText(/password/i), "AdminPassword123");
    await user.click(screen.getByRole("button", { name: /sign in/i }));

    await user.click(await screen.findByRole("button", { name: /^edit$/i }));

    expect(
      screen.getByRole("heading", { name: /edit event/i })
    ).toBeInTheDocument();
    const nameInput = screen.getByLabelText(/^name$/i);
    expect(nameInput).toHaveValue("Python Summit");

    await user.clear(nameInput);
    await user.type(nameInput, "Python Summit Updated");
    await user.click(screen.getByRole("button", { name: /update event/i }));

    await waitFor(() => {
      expect(globalThis.fetch).toHaveBeenCalledWith(
        "/api/events/10",
        expect.objectContaining({
          method: "PUT",
          headers: expect.objectContaining({
            Authorization: `Bearer ${adminToken}`,
          }),
        })
      );
    });

    expect(
      await screen.findByText("Python Summit Updated")
    ).toBeInTheDocument();
  });

  it("allows an admin to delete an event and displays 409 booking conflict errors", async () => {
    const user = userEvent.setup();
    const adminToken = makeJwt({ sub: "1", role: "admin", exp: 9999999999 });
    const existingEvent = {
      id: 10,
      event_code: "EVT-001",
      name: "Python Summit",
      venue: "Grand Hall",
      category: "Conference",
      starts_at: "2027-05-15T18:30:00Z",
      ticket_price: "49.99",
      seats_available: 150,
    };

    globalThis.fetch
      .mockImplementationOnce(() =>
        jsonResponse({ access_token: adminToken, token_type: "bearer" }, 200)
      )
      .mockImplementationOnce(() => jsonResponse([existingEvent], 200))
      .mockImplementationOnce(() =>
        jsonResponse({ detail: "Cannot delete event with existing bookings" }, 409)
      )
      .mockImplementationOnce(() =>
        Promise.resolve({
          ok: true,
          status: 204,
          json: () => Promise.reject(new SyntaxError("Unexpected end of JSON")),
        })
      )
      .mockImplementationOnce(() => jsonResponse([], 200));

    render(<App />);

    await user.type(screen.getByLabelText(/email/i), "admin@example.com");
    await user.type(screen.getByLabelText(/password/i), "AdminPassword123");
    await user.click(screen.getByRole("button", { name: /sign in/i }));

    await user.click(await screen.findByRole("button", { name: /^delete$/i }));
    expect(
      await screen.findByText(/cannot delete event with existing bookings/i)
    ).toBeInTheDocument();

    await user.click(screen.getByRole("button", { name: /^delete$/i }));

    await waitFor(() => {
      expect(globalThis.fetch).toHaveBeenCalledWith(
        "/api/events/10",
        expect.objectContaining({
          method: "DELETE",
          headers: expect.objectContaining({
            Authorization: `Bearer ${adminToken}`,
          }),
        })
      );
    });

    expect(
      await screen.findByText(/no upcoming events/i)
    ).toBeInTheDocument();
  });

  it("allows logged-in users to open top search, choose search basis filters, search, and reset", async () => {
    const user = userEvent.setup();
    const userToken = makeJwt({ sub: "2", role: "user", exp: 9999999999 });
    const initialEvents = [
      {
        id: 10,
        event_code: "EVT-001",
        name: "Python Summit",
        venue: "Grand Hall",
        category: "Conference",
        starts_at: "2027-05-15T18:30:00Z",
        ticket_price: "49.99",
        seats_available: 150,
      },
      {
        id: 11,
        event_code: "EVT-002",
        name: "Jazz Night",
        venue: "Blue Note",
        category: "Music",
        starts_at: "2027-06-01T20:00:00Z",
        ticket_price: "25.00",
        seats_available: 80,
      },
    ];

    globalThis.fetch
      .mockImplementationOnce(() =>
        jsonResponse({ access_token: userToken, token_type: "bearer" }, 200)
      )
      .mockImplementationOnce(() => jsonResponse(initialEvents, 200))
      .mockImplementationOnce(() => jsonResponse([initialEvents[0]], 200))
      .mockImplementationOnce(() => jsonResponse(initialEvents, 200));

    render(<App />);

    await user.type(screen.getByLabelText(/email/i), "user@example.com");
    await user.type(screen.getByLabelText(/password/i), "StrongPassword123");
    await user.click(screen.getByRole("button", { name: /sign in/i }));

    expect(await screen.findByText("Python Summit")).toBeInTheDocument();
    expect(screen.getByText("Jazz Night")).toBeInTheDocument();

    // Search panel is collapsed behind the top Search Events button initially
    expect(screen.queryByLabelText(/search name/i)).not.toBeInTheDocument();
    expect(screen.queryByLabelText(/location/i)).not.toBeInTheDocument();

    const searchToggle = screen.getByRole("button", {
      name: /search events/i,
    });
    const header = screen.getByRole("banner");
    expect(header).toContainElement(searchToggle);

    await user.click(searchToggle);

    // User chooses which search criteria to use
    expect(screen.queryByLabelText(/search name/i)).not.toBeInTheDocument();

    await user.click(screen.getByRole("button", { name: /^name$/i }));
    await user.click(screen.getByRole("button", { name: /^location$/i }));
    await user.click(screen.getByRole("button", { name: /^event type$/i }));
    await user.click(screen.getByRole("button", { name: /^date range$/i }));
    await user.click(screen.getByRole("button", { name: /^price range$/i }));

    await user.type(screen.getByLabelText(/search name/i), "python");
    await user.type(screen.getByLabelText(/location/i), "grand");
    await user.type(screen.getByLabelText(/event type/i), "Conference");
    await user.type(screen.getByLabelText(/date from/i), "2027-05-01");
    await user.type(screen.getByLabelText(/date to/i), "2027-05-31");
    await user.type(screen.getByLabelText(/min price/i), "20");
    await user.type(screen.getByLabelText(/max price/i), "60");

    // Deselecting a basis clears and hides its input so it is not sent
    await user.click(screen.getByRole("button", { name: /^location$/i }));
    expect(screen.queryByLabelText(/location/i)).not.toBeInTheDocument();
    await user.click(screen.getByRole("button", { name: /^location$/i }));
    expect(screen.getByLabelText(/location/i)).toHaveValue("");
    await user.type(screen.getByLabelText(/location/i), "grand");

    await user.click(screen.getByRole("button", { name: /^search$/i }));

    await waitFor(() => {
      const searchCall = globalThis.fetch.mock.calls.find(([url]) =>
        url.startsWith("/api/events/search")
      );
      expect(searchCall).toBeDefined();
      const [calledUrl, opts] = searchCall;
      const params = new URLSearchParams(calledUrl.split("?")[1]);
      expect(params.get("name")).toBe("python");
      expect(params.get("venue")).toBe("grand");
      expect(params.get("category")).toBe("Conference");
      expect(params.get("date_from")).toBe("2027-05-01");
      expect(params.get("date_to")).toBe("2027-05-31");
      expect(params.get("min_price")).toBe("20");
      expect(params.get("max_price")).toBe("60");
      expect(opts.headers.Authorization).toBe(`Bearer ${userToken}`);
    });

    await waitFor(() => {
      expect(screen.queryByText("Jazz Night")).not.toBeInTheDocument();
    });
    expect(screen.getByText("Python Summit")).toBeInTheDocument();

    await user.click(screen.getByRole("button", { name: /^reset$/i }));
    expect(await screen.findByText("Jazz Night")).toBeInTheDocument();
  });

  it("displays validation errors when search returns 422", async () => {
    const user = userEvent.setup();
    const userToken = makeJwt({ sub: "2", role: "user", exp: 9999999999 });

    globalThis.fetch
      .mockImplementationOnce(() =>
        jsonResponse({ access_token: userToken, token_type: "bearer" }, 200)
      )
      .mockImplementationOnce(() => jsonResponse([], 200))
      .mockImplementationOnce(() =>
        jsonResponse(
          {
            detail: [
              { msg: "Value error, date_from must not be after date_to" },
            ],
          },
          422
        )
      );

    render(<App />);

    await user.type(screen.getByLabelText(/email/i), "user@example.com");
    await user.type(screen.getByLabelText(/password/i), "StrongPassword123");
    await user.click(screen.getByRole("button", { name: /sign in/i }));

    await user.click(
      await screen.findByRole("button", { name: /search events/i })
    );
    await user.click(screen.getByRole("button", { name: /^date range$/i }));
    await user.type(screen.getByLabelText(/date from/i), "2027-06-20");
    await user.type(screen.getByLabelText(/date to/i), "2027-06-10");
    await user.click(screen.getByRole("button", { name: /^search$/i }));

    expect(
      await screen.findByText(/date_from must not be after date_to/i)
    ).toBeInTheDocument();
  });

  it("opens ticket input on Book click, validates float/negative/zero, and confirms booking", async () => {
    const user = userEvent.setup();
    const userToken = makeJwt({ sub: "2", role: "user", exp: 9999999999 });
    const initialEvent = {
      id: 10,
      event_code: "EVT-001",
      name: "Python Summit",
      venue: "Grand Hall",
      category: "Conference",
      starts_at: "2027-05-15T18:30:00Z",
      ticket_price: "49.99",
      seats_available: 10,
    };
    const updatedEvent = { ...initialEvent, seats_available: 7 };
    const bookingResponse = {
      id: 1,
      user_id: 2,
      event_id: 10,
      tickets: 3,
      total_price: "149.97",
      booked_at: "2026-12-11T00:00:00Z",
      status: "confirmed",
    };

    globalThis.fetch
      .mockImplementationOnce(() =>
        jsonResponse({ access_token: userToken, token_type: "bearer" }, 200)
      )
      .mockImplementationOnce(() => jsonResponse([initialEvent], 200))
      .mockImplementationOnce(() => jsonResponse(bookingResponse, 201))
      .mockImplementationOnce(() => jsonResponse([updatedEvent], 200));

    render(<App />);

    await user.type(screen.getByLabelText(/email/i), "user@example.com");
    await user.type(screen.getByLabelText(/password/i), "StrongPassword123");
    await user.click(screen.getByRole("button", { name: /sign in/i }));

    expect(await screen.findByText("Python Summit")).toBeInTheDocument();
    expect(screen.queryByLabelText(/tickets/i)).not.toBeInTheDocument();

    await user.click(screen.getByRole("button", { name: /^book$/i }));

    const ticketsInput = await screen.findByLabelText(/tickets/i);
    for (const invalidValue of ["1.5", "-2", "0", "abc"]) {
      await user.clear(ticketsInput);
      await user.type(ticketsInput, invalidValue);
      await user.click(
        screen.getByRole("button", { name: /confirm booking/i })
      );
      expect(
        await screen.findByText(/whole number of tickets/i)
      ).toBeInTheDocument();
    }

    expect(
      globalThis.fetch.mock.calls.some(([url]) =>
        url.includes("/book")
      )
    ).toBe(false);

    await user.clear(ticketsInput);
    await user.type(ticketsInput, "3");
    await user.click(
      screen.getByRole("button", { name: /confirm booking/i })
    );

    await waitFor(() => {
      expect(globalThis.fetch).toHaveBeenCalledWith(
        "/api/events/10/book",
        expect.objectContaining({
          method: "POST",
          headers: expect.objectContaining({
            Authorization: `Bearer ${userToken}`,
          }),
          body: JSON.stringify({ tickets: 3 }),
        })
      );
    });

    expect(
      await screen.findByText(/booked 3 ticket\(s\).*149\.97/i)
    ).toBeInTheDocument();
    expect(await screen.findByText(/7 seats available/i)).toBeInTheDocument();
  });

  it("displays booking error when booking fails and disables sold out events", async () => {
    const user = userEvent.setup();
    const userToken = makeJwt({ sub: "2", role: "user", exp: 9999999999 });
    const limitedEvent = {
      id: 10,
      event_code: "EVT-001",
      name: "Python Summit",
      venue: "Grand Hall",
      category: "Conference",
      starts_at: "2027-05-15T18:30:00Z",
      ticket_price: "49.99",
      seats_available: 4,
    };
    const soldOutEvent = {
      id: 11,
      event_code: "EVT-002",
      name: "Sold Out Show",
      venue: "Small Club",
      category: "Music",
      starts_at: "2027-05-20T18:30:00Z",
      ticket_price: "25.00",
      seats_available: 0,
    };

    globalThis.fetch
      .mockImplementationOnce(() =>
        jsonResponse({ access_token: userToken, token_type: "bearer" }, 200)
      )
      .mockImplementationOnce(() =>
        jsonResponse([limitedEvent, soldOutEvent], 200)
      )
      .mockImplementationOnce(() =>
        jsonResponse({ detail: "Only 4 seats available" }, 409)
      );

    render(<App />);

    await user.type(screen.getByLabelText(/email/i), "user@example.com");
    await user.type(screen.getByLabelText(/password/i), "StrongPassword123");
    await user.click(screen.getByRole("button", { name: /sign in/i }));

    expect(await screen.findByText(/^sold out$/i)).toBeInTheDocument();
    const bookButtons = screen.getAllByRole("button", { name: /^book$/i });
    expect(bookButtons[1]).toBeDisabled();

    await user.click(bookButtons[0]);
    const ticketsInput = await screen.findByLabelText(/tickets/i);
    await user.clear(ticketsInput);
    await user.type(ticketsInput, "5");
    await user.click(
      screen.getByRole("button", { name: /confirm booking/i })
    );

    expect(
      await screen.findByText(/only 4 seats available/i)
    ).toBeInTheDocument();
  });

  it("allows a logged-in user to view their bookings on the My Bookings tab", async () => {
    const user = userEvent.setup();
    const userToken = makeJwt({ sub: "2", role: "user", exp: 9999999999 });
    const myBookings = [
      {
        id: 5,
        user_id: 2,
        event_id: 10,
        event_name: "Python Summit",
        event_starts_at: "2027-05-15T18:30:00Z",
        tickets: 3,
        total_price: "149.97",
        booked_at: "2026-12-11T01:00:00Z",
        status: "confirmed",
      },
    ];

    globalThis.fetch
      .mockImplementationOnce(() =>
        jsonResponse({ access_token: userToken, token_type: "bearer" }, 200)
      )
      .mockImplementationOnce(() => jsonResponse([], 200))
      .mockImplementationOnce(() => jsonResponse(myBookings, 200))
      .mockImplementationOnce(() => jsonResponse([], 200));

    render(<App />);

    await user.type(screen.getByLabelText(/email/i), "user@example.com");
    await user.type(screen.getByLabelText(/password/i), "StrongPassword123");
    await user.click(screen.getByRole("button", { name: /sign in/i }));

    expect(
      await screen.findByText(/no upcoming events/i)
    ).toBeInTheDocument();
    expect(
      screen.queryByRole("button", { name: /add seats/i })
    ).not.toBeInTheDocument();

    await user.click(screen.getByRole("button", { name: /my bookings/i }));

    await waitFor(() => {
      expect(globalThis.fetch).toHaveBeenCalledWith(
        "/api/bookings/me",
        expect.objectContaining({
          headers: expect.objectContaining({
            Authorization: `Bearer ${userToken}`,
          }),
        })
      );
    });

    expect(await screen.findByText("Python Summit")).toBeInTheDocument();
    expect(screen.getByText(/3 ticket\(s\)/i)).toBeInTheDocument();
    expect(screen.getByText(/149\.97/)).toBeInTheDocument();
    expect(screen.getByText(/confirmed/i)).toBeInTheDocument();

    await user.click(screen.getByRole("button", { name: /^events$/i }));
    expect(
      await screen.findByText(/no upcoming events/i)
    ).toBeInTheDocument();
  });

  it("allows an admin to add seats with strict positive integer validation", async () => {
    const user = userEvent.setup();
    const adminToken = makeJwt({ sub: "1", role: "admin", exp: 9999999999 });
    const initialEvent = {
      id: 10,
      event_code: "EVT-001",
      name: "Python Summit",
      venue: "Grand Hall",
      category: "Conference",
      starts_at: "2027-05-15T18:30:00Z",
      ticket_price: "49.99",
      seats_available: 10,
    };
    const updatedEvent = { ...initialEvent, seats_available: 35 };

    globalThis.fetch
      .mockImplementationOnce(() =>
        jsonResponse({ access_token: adminToken, token_type: "bearer" }, 200)
      )
      .mockImplementationOnce(() => jsonResponse([initialEvent], 200))
      .mockImplementationOnce(() => jsonResponse(updatedEvent, 200))
      .mockImplementationOnce(() => jsonResponse([updatedEvent], 200));

    render(<App />);

    await user.type(screen.getByLabelText(/email/i), "admin@example.com");
    await user.type(screen.getByLabelText(/password/i), "AdminPassword123");
    await user.click(screen.getByRole("button", { name: /sign in/i }));

    await user.click(await screen.findByRole("button", { name: /add seats/i }));
    const seatsInput = await screen.findByLabelText(/seats to add/i);

    for (const invalid of ["1.5", "-3", "0"]) {
      await user.clear(seatsInput);
      await user.type(seatsInput, invalid);
      await user.click(screen.getByRole("button", { name: /confirm seats/i }));
      expect(
        await screen.findByText(/whole number of seats/i)
      ).toBeInTheDocument();
    }

    expect(
      globalThis.fetch.mock.calls.some(([url]) => url.includes("/add-seats"))
    ).toBe(false);

    await user.clear(seatsInput);
    await user.type(seatsInput, "25");
    await user.click(screen.getByRole("button", { name: /confirm seats/i }));

    await waitFor(() => {
      expect(globalThis.fetch).toHaveBeenCalledWith(
        "/api/events/10/add-seats",
        expect.objectContaining({
          method: "POST",
          headers: expect.objectContaining({
            Authorization: `Bearer ${adminToken}`,
          }),
          body: JSON.stringify({ seats: 25 }),
        })
      );
    });

    expect(await screen.findByText(/35 seats available/i)).toBeInTheDocument();
  });

  it("shows Cancel Booking only for confirmed upcoming bookings, asks confirmation, cancels, and handles errors", async () => {
    const user = userEvent.setup();
    const userToken = makeJwt({ sub: "2", role: "user", exp: 9999999999 });
    const bookingsInitial = [
      {
        id: 5,
        user_id: 2,
        event_id: 10,
        event_name: "Upcoming Confirmed Event",
        event_starts_at: "2028-05-15T18:30:00Z",
        tickets: 2,
        total_price: "99.98",
        booked_at: "2026-12-11T01:00:00Z",
        status: "confirmed",
      },
      {
        id: 6,
        user_id: 2,
        event_id: 11,
        event_name: "Already Cancelled Event",
        event_starts_at: "2028-06-15T18:30:00Z",
        tickets: 1,
        total_price: "25.00",
        booked_at: "2026-12-10T10:00:00Z",
        status: "cancelled",
      },
      {
        id: 7,
        user_id: 2,
        event_id: 12,
        event_name: "Past Started Event",
        event_starts_at: "2020-01-15T18:30:00Z",
        tickets: 1,
        total_price: "15.00",
        booked_at: "2020-01-01T10:00:00Z",
        status: "confirmed",
      },
    ];
    const bookingsAfterCancel = [
      { ...bookingsInitial[0], status: "cancelled" },
      bookingsInitial[1],
      bookingsInitial[2],
    ];

    globalThis.fetch
      .mockImplementationOnce(() =>
        jsonResponse({ access_token: userToken, token_type: "bearer" }, 200)
      )
      .mockImplementationOnce(() => jsonResponse([], 200))
      .mockImplementationOnce(() => jsonResponse(bookingsInitial, 200))
      .mockImplementationOnce(() =>
        jsonResponse(
          { detail: "Cannot cancel booking after the event has started" },
          409
        )
      )
      .mockImplementationOnce(() =>
        jsonResponse(bookingsAfterCancel[0], 200)
      )
      .mockImplementationOnce(() => jsonResponse(bookingsAfterCancel, 200));

    render(<App />);

    await user.type(screen.getByLabelText(/email/i), "user@example.com");
    await user.type(screen.getByLabelText(/password/i), "StrongPassword123");
    await user.click(screen.getByRole("button", { name: /sign in/i }));

    await user.click(await screen.findByRole("button", { name: /my bookings/i }));

    expect(
      await screen.findByText("Upcoming Confirmed Event")
    ).toBeInTheDocument();
    expect(screen.getByText("Already Cancelled Event")).toBeInTheDocument();
    expect(screen.getByText("Past Started Event")).toBeInTheDocument();

    // Only the confirmed upcoming booking (#5) shows a Cancel Booking button
    const cancelButtons = screen.getAllByRole("button", {
      name: /cancel booking/i,
    });
    expect(cancelButtons).toHaveLength(1);

    // Asking for confirmation and aborting via Keep Booking makes no API call
    await user.click(cancelButtons[0]);
    expect(
      await screen.findByRole("button", { name: /confirm cancel/i })
    ).toBeInTheDocument();
    await user.click(screen.getByRole("button", { name: /keep booking/i }));
    expect(
      screen.queryByRole("button", { name: /confirm cancel/i })
    ).not.toBeInTheDocument();
    expect(
      globalThis.fetch.mock.calls.some(([url]) => url.includes("/cancel"))
    ).toBe(false);

    // Confirming when backend rejects shows the 409 error
    await user.click(screen.getByRole("button", { name: /cancel booking/i }));
    await user.click(screen.getByRole("button", { name: /confirm cancel/i }));
    expect(
      await screen.findByText(/cannot cancel booking after the event has started/i)
    ).toBeInTheDocument();

    // Confirming successfully posts to /api/bookings/5/cancel and refreshes bookings
    await user.click(screen.getByRole("button", { name: /confirm cancel/i }));

    await waitFor(() => {
      expect(globalThis.fetch).toHaveBeenCalledWith(
        "/api/bookings/5/cancel",
        expect.objectContaining({
          method: "POST",
          headers: expect.objectContaining({
            Authorization: `Bearer ${userToken}`,
          }),
        })
      );
    });

    await waitFor(() => {
      expect(
        screen.queryByRole("button", { name: /cancel booking/i })
      ).not.toBeInTheDocument();
    });
    expect(await screen.findByText(/cancelled booking #5/i)).toBeInTheDocument();
  });

  it("allows user to choose number of tickets to cancel with validation and partial update", async () => {
    const user = userEvent.setup();
    const userToken = makeJwt({ sub: "2", role: "user", exp: 9999999999 });
    const initialBookings = [
      {
        id: 5,
        user_id: 2,
        event_id: 10,
        event_name: "Python Summit",
        event_starts_at: "2028-05-15T18:30:00Z",
        tickets: 10,
        total_price: "250.00",
        booked_at: "2026-12-11T01:00:00Z",
        status: "confirmed",
      },
    ];
    const updatedBookings = [
      {
        ...initialBookings[0],
        tickets: 6,
        total_price: "150.00",
      },
    ];

    globalThis.fetch
      .mockImplementationOnce(() =>
        jsonResponse({ access_token: userToken, token_type: "bearer" }, 200)
      )
      .mockImplementationOnce(() => jsonResponse([], 200))
      .mockImplementationOnce(() => jsonResponse(initialBookings, 200))
      .mockImplementationOnce(() =>
        jsonResponse(updatedBookings[0], 200)
      )
      .mockImplementationOnce(() => jsonResponse(updatedBookings, 200));

    render(<App />);

    await user.type(screen.getByLabelText(/email/i), "user@example.com");
    await user.type(screen.getByLabelText(/password/i), "StrongPassword123");
    await user.click(screen.getByRole("button", { name: /sign in/i }));

    await user.click(await screen.findByRole("button", { name: /my bookings/i }));
    expect(await screen.findByText(/10 ticket\(s\)/i)).toBeInTheDocument();

    await user.click(screen.getByRole("button", { name: /cancel booking/i }));
    const cancelTicketsInput = await screen.findByLabelText(
      /tickets to cancel/i
    );
    expect(cancelTicketsInput).toHaveValue(10);

    for (const invalid of ["0", "-2", "1.5", "11", "abc"]) {
      await user.clear(cancelTicketsInput);
      await user.type(cancelTicketsInput, invalid);
      await user.click(
        screen.getByRole("button", { name: /confirm cancel/i })
      );
      expect(
        await screen.findByText(/whole number of tickets between 1 and 10/i)
      ).toBeInTheDocument();
    }

    expect(
      globalThis.fetch.mock.calls.some(([url]) => url.includes("/cancel"))
    ).toBe(false);

    await user.clear(cancelTicketsInput);
    await user.type(cancelTicketsInput, "4");
    await user.click(screen.getByRole("button", { name: /confirm cancel/i }));

    await waitFor(() => {
      expect(globalThis.fetch).toHaveBeenCalledWith(
        "/api/bookings/5/cancel",
        expect.objectContaining({
          method: "POST",
          headers: expect.objectContaining({
            Authorization: `Bearer ${userToken}`,
          }),
          body: JSON.stringify({ tickets: 4 }),
        })
      );
    });

    expect(await screen.findByText(/6 ticket\(s\)/i)).toBeInTheDocument();
    expect(
      await screen.findByText(/cancelled 4 ticket\(s\).*booking #5/i)
    ).toBeInTheDocument();
  });

  it("hides View bookings button for normal users", async () => {
    const user = userEvent.setup();
    const userToken = makeJwt({ sub: "2", role: "user", exp: 9999999999 });
    const upcomingEvents = [
      {
        id: 10,
        event_code: "EVT-001",
        name: "Python Summit",
        venue: "Grand Hall",
        category: "Conference",
        starts_at: "2027-05-15T18:30:00Z",
        ticket_price: "49.99",
        seats_available: 150,
      },
    ];

    globalThis.fetch
      .mockImplementationOnce(() =>
        jsonResponse({ access_token: userToken, token_type: "bearer" }, 200)
      )
      .mockImplementationOnce(() => jsonResponse(upcomingEvents, 200));

    render(<App />);

    await user.type(screen.getByLabelText(/email/i), "user@example.com");
    await user.type(screen.getByLabelText(/password/i), "StrongPassword123");
    await user.click(screen.getByRole("button", { name: /sign in/i }));

    expect(await screen.findByText("Python Summit")).toBeInTheDocument();
    expect(
      screen.queryByRole("button", { name: /view bookings/i })
    ).not.toBeInTheDocument();
  });

  it("allows an admin to view event bookings table with loading, empty, and error states", async () => {
    const user = userEvent.setup();
    const adminToken = makeJwt({ sub: "1", role: "admin", exp: 9999999999 });
    const adminEvent = {
      id: 10,
      event_code: "EVT-001",
      name: "Python Summit",
      venue: "Grand Hall",
      category: "Conference",
      starts_at: "2027-05-15T18:30:00Z",
      ticket_price: "49.99",
      seats_available: 145,
    };

    let resolveFirstFetch;
    const deferredFirstFetch = new Promise((resolve) => {
      resolveFirstFetch = resolve;
    });

    globalThis.fetch
      .mockImplementationOnce(() =>
        jsonResponse({ access_token: adminToken, token_type: "bearer" }, 200)
      )
      .mockImplementationOnce(() => jsonResponse([adminEvent], 200))
      .mockImplementationOnce(() => deferredFirstFetch)
      .mockImplementationOnce(() =>
        jsonResponse({ total_confirmed_tickets: 0, bookings: [] }, 200)
      )
      .mockImplementationOnce(() =>
        jsonResponse({ detail: "Failed to load event bookings" }, 500)
      );

    render(<App />);

    await user.type(screen.getByLabelText(/email/i), "admin@example.com");
    await user.type(screen.getByLabelText(/password/i), "AdminPassword123");
    await user.click(screen.getByRole("button", { name: /sign in/i }));

    const viewBookingsBtn = await screen.findByRole("button", {
      name: /view bookings/i,
    });
    await user.click(viewBookingsBtn);

    // Loading state visible while fetch is in flight
    expect(
      await screen.findByText(/loading event bookings/i)
    ).toBeInTheDocument();

    resolveFirstFetch(
      jsonResponse(
        {
          total_confirmed_tickets: 3,
          bookings: [
            {
              id: 21,
              user_email: "alice@example.com",
              tickets: 3,
              total_price: "149.97",
              booked_at: "2026-12-11T01:00:00Z",
              status: "confirmed",
            },
            {
              id: 20,
              user_email: "bob@example.com",
              tickets: 2,
              total_price: "99.98",
              booked_at: "2026-12-10T10:00:00Z",
              status: "cancelled",
            },
          ],
        },
        200
      )
    );

    await waitFor(() => {
      expect(globalThis.fetch).toHaveBeenCalledWith(
        "/api/events/10/bookings",
        expect.objectContaining({
          headers: expect.objectContaining({
            Authorization: `Bearer ${adminToken}`,
          }),
        })
      );
    });

    expect(
      await screen.findByText(/total confirmed tickets:\s*3/i)
    ).toBeInTheDocument();
    const table = screen.getByRole("table");
    expect(table).toBeInTheDocument();
    expect(screen.getByRole("columnheader", { name: /email/i })).toBeInTheDocument();
    expect(screen.getByRole("columnheader", { name: /tickets/i })).toBeInTheDocument();
    expect(screen.getByRole("columnheader", { name: /total price/i })).toBeInTheDocument();
    expect(screen.getByRole("columnheader", { name: /booked at/i })).toBeInTheDocument();
    expect(screen.getByRole("columnheader", { name: /status/i })).toBeInTheDocument();

    expect(screen.getByText("alice@example.com")).toBeInTheDocument();
    expect(screen.getByText(/149\.97/)).toBeInTheDocument();
    expect(screen.getByText("confirmed")).toBeInTheDocument();
    expect(screen.getByText("bob@example.com")).toBeInTheDocument();
    expect(screen.getByText(/99\.98/)).toBeInTheDocument();
    expect(screen.getByText("cancelled")).toBeInTheDocument();

    // Empty state
    await user.click(screen.getByRole("button", { name: /close/i }));
    await user.click(screen.getByRole("button", { name: /view bookings/i }));
    expect(
      await screen.findByText(/total confirmed tickets:\s*0/i)
    ).toBeInTheDocument();
    expect(
      await screen.findByText(/no bookings for this event/i)
    ).toBeInTheDocument();

    // Error state
    await user.click(screen.getByRole("button", { name: /close/i }));
    await user.click(screen.getByRole("button", { name: /view bookings/i }));
    expect(
      await screen.findByText(/failed to load event bookings/i)
    ).toBeInTheDocument();
  });
});
