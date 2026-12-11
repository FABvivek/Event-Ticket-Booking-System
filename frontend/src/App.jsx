import { useCallback, useEffect, useState } from "react";
import {
  BrowserRouter,
  Navigate,
  Route,
  Routes,
  useLocation,
  useNavigate,
} from "react-router-dom";

import AuthForm from "./components/AuthForm";
import EventBookingsModal from "./components/EventBookingsModal";
import EventForm from "./components/EventForm";
import EventSearchForm from "./components/EventSearchForm";
import EventsList from "./components/EventsList";
import MyBookingsList from "./components/MyBookingsList";
import { apiRequest, setUnauthorizedHandler } from "./lib/api";
import {
  clearToken,
  decodeJwtPayload,
  getStoredToken,
  storeToken,
} from "./lib/auth";

function buildEventsPath(filters) {
  if (!filters) {
    return "/api/events";
  }
  const params = new URLSearchParams();
  Object.entries(filters).forEach(([key, value]) => {
    const trimmed = typeof value === "string" ? value.trim() : "";
    if (trimmed) {
      params.set(key, trimmed);
    }
  });
  const queryString = params.toString();
  return queryString ? `/api/events/search?${queryString}` : "/api/events";
}

function AppShell() {
  const navigate = useNavigate();
  const location = useLocation();

  const [token, setToken] = useState(() => getStoredToken());
  const [authNotice, setAuthNotice] = useState("");
  const [events, setEvents] = useState([]);
  const [loadingEvents, setLoadingEvents] = useState(false);
  const [eventsError, setEventsError] = useState("");
  const [myBookings, setMyBookings] = useState([]);
  const [loadingBookings, setLoadingBookings] = useState(false);
  const [bookingsError, setBookingsError] = useState("");
  const [editingEvent, setEditingEvent] = useState(null);
  const [actionError, setActionError] = useState("");
  const [actionNotice, setActionNotice] = useState("");
  const [deletingId, setDeletingId] = useState(null);
  const [bookingId, setBookingId] = useState(null);
  const [cancellingBookingId, setCancellingBookingId] = useState(null);
  const [addingSeatsId, setAddingSeatsId] = useState(null);
  const [activeFilters, setActiveFilters] = useState(null);
  const [isSearchOpen, setIsSearchOpen] = useState(false);
  const [viewingBookingsEvent, setViewingBookingsEvent] = useState(null);
  const [eventBookingsData, setEventBookingsData] = useState(null);
  const [loadingEventBookings, setLoadingEventBookings] = useState(false);
  const [eventBookingsError, setEventBookingsError] = useState("");

  const claims = decodeJwtPayload(token);
  const isAdmin = claims?.role === "admin";
  const isBookingsRoute = location.pathname === "/bookings";
  const activeFilterCount = activeFilters
    ? Object.values(activeFilters).filter(
        (value) => typeof value === "string" && value.trim() !== ""
      ).length
    : 0;

  const handleLogout = useCallback(() => {
    clearToken();
    setToken(null);
    setEvents([]);
    setEventsError("");
    setMyBookings([]);
    setBookingsError("");
    setEditingEvent(null);
    setActionError("");
    setActionNotice("");
    setDeletingId(null);
    setBookingId(null);
    setCancellingBookingId(null);
    setAddingSeatsId(null);
    setActiveFilters(null);
    setIsSearchOpen(false);
    setViewingBookingsEvent(null);
    setEventBookingsData(null);
    setLoadingEventBookings(false);
    setEventBookingsError("");
    setAuthNotice("");
    navigate("/login");
  }, [navigate]);

  useEffect(() => {
    setUnauthorizedHandler(handleLogout);
    return () => setUnauthorizedHandler(null);
  }, [handleLogout]);

  const loadEvents = useCallback(
    async (filtersOverride) => {
      if (!token) {
        return;
      }
      const filtersToUse =
        filtersOverride !== undefined ? filtersOverride : activeFilters;
      setLoadingEvents(true);
      setEventsError("");
      try {
        const data = await apiRequest(buildEventsPath(filtersToUse), {
          token,
        });
        setEvents(data);
      } catch (err) {
        if (err.status !== 401) {
          setEventsError(err.message);
        }
      } finally {
        setLoadingEvents(false);
      }
    },
    [token, activeFilters]
  );

  const loadMyBookings = useCallback(async () => {
    if (!token) {
      return;
    }
    setLoadingBookings(true);
    setBookingsError("");
    try {
      const data = await apiRequest("/api/bookings/me", { token });
      setMyBookings(data);
    } catch (err) {
      if (err.status !== 401) {
        setBookingsError(err.message);
      }
    } finally {
      setLoadingBookings(false);
    }
  }, [token]);

  useEffect(() => {
    if (!token) {
      return;
    }
    if (isBookingsRoute) {
      loadMyBookings();
    } else {
      loadEvents(null);
    }
  }, [token]); // eslint-disable-line react-hooks/exhaustive-deps

  const handleLoginSuccess = (newToken) => {
    storeToken(newToken);
    setAuthNotice("");
    setToken(newToken);
    navigate("/");
  };

  const handleSwitchAuthMode = (nextMode) => {
    setAuthNotice("");
    navigate(nextMode === "register" ? "/register" : "/login");
  };

  const handleRegisterSuccess = () => {
    setAuthNotice("Account created! You can now sign in.");
    navigate("/login");
  };

  const handleSwitchRoute = async (path) => {
    setActionError("");
    setActionNotice("");
    navigate(path);
    if (path === "/bookings") {
      await loadMyBookings();
    } else {
      await loadEvents();
    }
  };

  const handleEventSaved = async () => {
    setEditingEvent(null);
    setActionError("");
    setActionNotice("");
    await loadEvents();
  };

  const handleDeleteEvent = async (eventId) => {
    setActionError("");
    setActionNotice("");
    setDeletingId(eventId);
    try {
      await apiRequest(`/api/events/${eventId}`, {
        method: "DELETE",
        token,
      });
      if (editingEvent?.id === eventId) {
        setEditingEvent(null);
      }
      await loadEvents();
    } catch (err) {
      if (err.status !== 401) {
        setActionError(err.message);
      }
    } finally {
      setDeletingId(null);
    }
  };

  const handleBookEvent = async (eventItem, tickets) => {
    setActionError("");
    setActionNotice("");
    setBookingId(eventItem.id);
    try {
      const booking = await apiRequest(`/api/events/${eventItem.id}/book`, {
        method: "POST",
        token,
        body: { tickets },
      });
      setActionNotice(
        `Booked ${booking.tickets} ticket(s) for ${eventItem.name} — Total: $${booking.total_price}`
      );
      await loadEvents();
      return true;
    } catch (err) {
      if (err.status !== 401) {
        setActionError(err.message);
      }
      return false;
    } finally {
      setBookingId(null);
    }
  };

  const handleAddSeats = async (eventItem, seats) => {
    setActionError("");
    setActionNotice("");
    setAddingSeatsId(eventItem.id);
    try {
      await apiRequest(`/api/events/${eventItem.id}/add-seats`, {
        method: "POST",
        token,
        body: { seats },
      });
      setActionNotice(`Added ${seats} seat(s) to ${eventItem.name}.`);
      await loadEvents();
      return true;
    } catch (err) {
      if (err.status !== 401) {
        setActionError(err.message);
      }
      return false;
    } finally {
      setAddingSeatsId(null);
    }
  };

  const handleCancelBooking = async (booking, tickets) => {
    setActionError("");
    setActionNotice("");
    setCancellingBookingId(booking.id);
    const ticketsToCancel = tickets ?? booking.tickets;
    try {
      await apiRequest(`/api/bookings/${booking.id}/cancel`, {
        method: "POST",
        token,
        body: { tickets: ticketsToCancel },
      });
      if (ticketsToCancel < booking.tickets) {
        setActionNotice(
          `Cancelled ${ticketsToCancel} ticket(s) from booking #${booking.id} for ${booking.event_name}.`
        );
      } else {
        setActionNotice(
          `Cancelled booking #${booking.id} for ${booking.event_name}.`
        );
      }
      await loadMyBookings();
      return true;
    } catch (err) {
      if (err.status !== 401) {
        setActionError(err.message);
      }
      return false;
    } finally {
      setCancellingBookingId(null);
    }
  };

  const handleSearch = async (filters) => {
    setActionError("");
    setActionNotice("");
    setActiveFilters(filters);
    await loadEvents(filters);
  };

  const handleResetSearch = async () => {
    setActionError("");
    setActionNotice("");
    setActiveFilters(null);
    await loadEvents(null);
  };

  const handleToggleSearch = async () => {
    if (isBookingsRoute) {
      navigate("/");
      setIsSearchOpen(true);
      await loadEvents();
      return;
    }
    setIsSearchOpen((prev) => !prev);
  };

  const handleViewEventBookings = async (evt) => {
    setViewingBookingsEvent(evt);
    setEventBookingsData(null);
    setEventBookingsError("");
    setLoadingEventBookings(true);
    try {
      const data = await apiRequest(`/api/events/${evt.id}/bookings`, {
        token,
      });
      setEventBookingsData(data);
    } catch (err) {
      if (err.status !== 401) {
        setEventBookingsError(err.message);
      }
    } finally {
      setLoadingEventBookings(false);
    }
  };

  const handleCloseEventBookings = () => {
    setViewingBookingsEvent(null);
    setEventBookingsData(null);
    setEventBookingsError("");
    setLoadingEventBookings(false);
  };

  return (
    <div className="min-h-screen bg-slate-50">
      <header className="sticky top-0 z-30 border-b border-slate-200/90 bg-white/90 backdrop-blur">
        <div className="mx-auto flex max-w-5xl flex-wrap items-center justify-between gap-3 px-4 py-3.5 sm:px-6">
          <div className="flex items-center gap-2.5">
            <span
              aria-hidden="true"
              className="inline-flex h-9 w-9 items-center justify-center rounded-xl bg-indigo-600 text-white shadow-sm"
            >
              <svg
                className="h-5 w-5"
                viewBox="0 0 24 24"
                fill="none"
                stroke="currentColor"
                strokeWidth="2"
                strokeLinecap="round"
                strokeLinejoin="round"
              >
                <path d="M2 9a3 3 0 0 1 0 6v2a2 2 0 0 0 2 2h16a2 2 0 0 0 2-2v-2a3 3 0 0 1 0-6V7a2 2 0 0 0-2-2H4a2 2 0 0 0-2 2Z" />
                <path d="M13 5v2" />
                <path d="M13 17v2" />
                <path d="M13 11v2" />
              </svg>
            </span>
            <h1 className="text-lg font-bold tracking-tight text-slate-900 sm:text-xl">
              Event Ticket Booking System
            </h1>
          </div>

          {token && (
            <div className="flex flex-wrap items-center gap-2.5">
              <button
                type="button"
                aria-expanded={isSearchOpen && !isBookingsRoute}
                onClick={handleToggleSearch}
                className={`focus-ring inline-flex items-center gap-1.5 rounded-xl border px-3 py-1.5 text-xs font-semibold transition sm:text-sm ${
                  isSearchOpen && !isBookingsRoute
                    ? "border-indigo-600 bg-indigo-600 text-white shadow-sm"
                    : "border-slate-300 bg-white text-slate-700 hover:border-indigo-300 hover:bg-indigo-50/60"
                }`}
              >
                <svg
                  className="h-3.5 w-3.5"
                  viewBox="0 0 24 24"
                  fill="none"
                  stroke="currentColor"
                  strokeWidth="2"
                  strokeLinecap="round"
                  strokeLinejoin="round"
                  aria-hidden="true"
                >
                  <circle cx="11" cy="11" r="8" />
                  <line x1="21" y1="21" x2="16.65" y2="16.65" />
                </svg>
                <span>Search Events</span>
                {activeFilterCount > 0 && (
                  <span
                    className={`rounded-full px-1.5 py-0.5 text-[10px] font-bold leading-none ${
                      isSearchOpen && !isBookingsRoute
                        ? "bg-white text-indigo-600"
                        : "bg-indigo-100 text-indigo-700"
                    }`}
                  >
                    {activeFilterCount}
                  </span>
                )}
              </button>
              <nav
                aria-label="Primary navigation"
                className="flex gap-1 rounded-xl bg-slate-100 p-1"
              >
                <button
                  type="button"
                  onClick={() => handleSwitchRoute("/")}
                  className={`focus-ring rounded-lg px-3 py-1.5 text-xs font-semibold transition ${
                    !isBookingsRoute
                      ? "bg-white text-slate-900 shadow-sm"
                      : "text-slate-600 hover:text-slate-900"
                  }`}
                >
                  Events
                </button>
                <button
                  type="button"
                  onClick={() => handleSwitchRoute("/bookings")}
                  className={`focus-ring rounded-lg px-3 py-1.5 text-xs font-semibold transition ${
                    isBookingsRoute
                      ? "bg-white text-slate-900 shadow-sm"
                      : "text-slate-600 hover:text-slate-900"
                  }`}
                >
                  My Bookings
                </button>
              </nav>
              <span className="rounded-full bg-indigo-50 px-3 py-1 text-xs font-semibold uppercase tracking-wide text-indigo-700">
                {claims?.role || "user"}
              </span>
              <button
                type="button"
                onClick={handleLogout}
                className="focus-ring rounded-xl border border-slate-300 bg-white px-3 py-1.5 text-xs font-semibold text-slate-700 transition hover:bg-slate-100 sm:text-sm"
              >
                Log Out
              </button>
            </div>
          )}
        </div>
      </header>

      <main className="mx-auto max-w-5xl px-4 py-6 sm:px-6 sm:py-8">
        {!token ? (
          <Routes>
            <Route
              path="/login"
              element={
                <AuthForm
                  mode="login"
                  notice={authNotice}
                  onSwitchMode={handleSwitchAuthMode}
                  onLoginSuccess={handleLoginSuccess}
                />
              }
            />
            <Route
              path="/register"
              element={
                <AuthForm
                  mode="register"
                  onSwitchMode={handleSwitchAuthMode}
                  onRegisterSuccess={handleRegisterSuccess}
                />
              }
            />
            <Route path="*" element={<Navigate to="/login" replace />} />
          </Routes>
        ) : (
          <Routes>
            <Route
              path="/"
              element={
                <div className="space-y-6">
                  <EventSearchForm
                    isOpen={isSearchOpen}
                    onClose={() => setIsSearchOpen(false)}
                    onSearch={handleSearch}
                    onReset={handleResetSearch}
                    loading={loadingEvents}
                  />

                  <section className="rounded-2xl bg-gradient-to-r from-indigo-600 to-violet-600 px-6 py-6 text-white shadow-sm">
                    <div className="flex flex-wrap items-center justify-between gap-4">
                      <div>
                        <p className="text-xs font-semibold uppercase tracking-wider text-indigo-100">
                          Live Box Office
                        </p>
                        <p className="mt-1 text-xl font-bold sm:text-2xl">
                          Find your next unforgettable live experience
                        </p>
                      </div>
                      <div className="rounded-xl bg-white/15 px-4 py-2 text-right backdrop-blur-sm">
                        <p className="text-xs text-indigo-100">
                          Upcoming Events
                        </p>
                        <p className="text-xl font-bold">{events.length}</p>
                      </div>
                    </div>
                  </section>

                  {isAdmin && (
                    <EventForm
                      token={token}
                      editingEvent={editingEvent}
                      onCancelEdit={() => setEditingEvent(null)}
                      onEventSaved={handleEventSaved}
                    />
                  )}

                  <section>
                    <h2 className="mb-4 text-xl font-bold text-slate-900">
                      Upcoming Events
                    </h2>
                    <EventsList
                      events={events}
                      loading={loadingEvents}
                      error={eventsError}
                      isAdmin={isAdmin}
                      onEdit={setEditingEvent}
                      onDelete={handleDeleteEvent}
                      onBook={handleBookEvent}
                      onAddSeats={handleAddSeats}
                      onViewBookings={handleViewEventBookings}
                      actionError={actionError}
                      actionNotice={actionNotice}
                      onDismissNotice={() => setActionNotice("")}
                      onDismissError={() => setActionError("")}
                      deletingId={deletingId}
                      bookingId={bookingId}
                      addingSeatsId={addingSeatsId}
                    />
                  </section>

                  <EventBookingsModal
                    event={viewingBookingsEvent}
                    data={eventBookingsData}
                    loading={loadingEventBookings}
                    error={eventBookingsError}
                    onClose={handleCloseEventBookings}
                  />
                </div>
              }
            />
            <Route
              path="/bookings"
              element={
                <section>
                  <h2 className="mb-4 text-xl font-bold text-slate-900">
                    My Bookings
                  </h2>
                  <MyBookingsList
                    bookings={myBookings}
                    loading={loadingBookings}
                    error={bookingsError}
                    onCancelBooking={handleCancelBooking}
                    cancellingId={cancellingBookingId}
                    actionError={actionError}
                    actionNotice={actionNotice}
                    onDismissNotice={() => setActionNotice("")}
                    onDismissError={() => setActionError("")}
                  />
                </section>
              }
            />
            <Route path="*" element={<Navigate to="/" replace />} />
          </Routes>
        )}
      </main>
    </div>
  );
}

export default function App() {
  return (
    <BrowserRouter>
      <AppShell />
    </BrowserRouter>
  );
}
