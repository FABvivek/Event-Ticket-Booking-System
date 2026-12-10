import { useCallback, useEffect, useState } from "react";

import AuthForm from "./components/AuthForm";
import EventForm from "./components/EventForm";
import EventsList from "./components/EventsList";
import { apiRequest } from "./lib/api";
import {
  clearToken,
  decodeJwtPayload,
  getStoredToken,
  storeToken,
} from "./lib/auth";

export default function App() {
  const [token, setToken] = useState(() => getStoredToken());
  const [events, setEvents] = useState([]);
  const [loadingEvents, setLoadingEvents] = useState(false);
  const [eventsError, setEventsError] = useState("");
  const [editingEvent, setEditingEvent] = useState(null);
  const [actionError, setActionError] = useState("");
  const [deletingId, setDeletingId] = useState(null);

  const claims = decodeJwtPayload(token);
  const isAdmin = claims?.role === "admin";

  const handleLogout = useCallback(() => {
    clearToken();
    setToken(null);
    setEvents([]);
    setEventsError("");
    setEditingEvent(null);
    setActionError("");
    setDeletingId(null);
  }, []);

  const loadEvents = useCallback(async () => {
    if (!token) {
      return;
    }
    setLoadingEvents(true);
    setEventsError("");
    try {
      const data = await apiRequest("/api/events", { token });
      setEvents(data);
    } catch (err) {
      if (err.status === 401) {
        handleLogout();
        return;
      }
      setEventsError(err.message);
    } finally {
      setLoadingEvents(false);
    }
  }, [token, handleLogout]);

  useEffect(() => {
    loadEvents();
  }, [loadEvents]);

  const handleLoginSuccess = (newToken) => {
    storeToken(newToken);
    setToken(newToken);
  };

  const handleEventSaved = async () => {
    setEditingEvent(null);
    setActionError("");
    await loadEvents();
  };

  const handleDeleteEvent = async (eventId) => {
    setActionError("");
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
      if (err.status === 401) {
        handleLogout();
        return;
      }
      setActionError(err.message);
    } finally {
      setDeletingId(null);
    }
  };

  return (
    <main className="mx-auto max-w-4xl p-6">
      <header className="mb-8 flex flex-wrap items-center justify-between gap-4 border-b border-slate-200 pb-4">
        <h1 className="text-2xl font-bold text-slate-900">
          Event Ticket Booking System
        </h1>
        {token && (
          <div className="flex items-center gap-3">
            <span className="rounded-full bg-slate-200 px-3 py-1 text-xs font-semibold uppercase tracking-wide text-slate-700">
              {claims?.role || "user"}
            </span>
            <button
              type="button"
              onClick={handleLogout}
              className="rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-sm font-medium text-slate-700 transition hover:bg-slate-100"
            >
              Log Out
            </button>
          </div>
        )}
      </header>

      {!token ? (
        <AuthForm onLoginSuccess={handleLoginSuccess} />
      ) : (
        <div className="space-y-8">
          {isAdmin && (
            <EventForm
              token={token}
              editingEvent={editingEvent}
              onCancelEdit={() => setEditingEvent(null)}
              onEventSaved={handleEventSaved}
            />
          )}
          <section>
            <h2 className="mb-4 text-xl font-semibold text-slate-900">
              Upcoming Events
            </h2>
            <EventsList
              events={events}
              loading={loadingEvents}
              error={eventsError}
              isAdmin={isAdmin}
              onEdit={setEditingEvent}
              onDelete={handleDeleteEvent}
              actionError={actionError}
              deletingId={deletingId}
            />
          </section>
        </div>
      )}
    </main>
  );
}
