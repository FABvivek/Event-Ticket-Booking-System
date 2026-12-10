import { useEffect, useState } from "react";

import { apiRequest } from "../lib/api";

const INITIAL_FORM = {
  eventCode: "",
  name: "",
  venue: "",
  category: "",
  startsAt: "",
  ticketPrice: "",
  seatsAvailable: "",
};

function toDateTimeLocal(isoString) {
  if (!isoString) {
    return "";
  }
  const date = new Date(isoString);
  const pad = (value) => String(value).padStart(2, "0");
  return `${date.getFullYear()}-${pad(date.getMonth() + 1)}-${pad(
    date.getDate()
  )}T${pad(date.getHours())}:${pad(date.getMinutes())}`;
}

export default function EventForm({
  token,
  editingEvent = null,
  onCancelEdit,
  onEventSaved,
}) {
  const [form, setForm] = useState(INITIAL_FORM);
  const [error, setError] = useState("");
  const [submitting, setSubmitting] = useState(false);

  useEffect(() => {
    setError("");
    if (editingEvent) {
      setForm({
        eventCode: editingEvent.event_code,
        name: editingEvent.name,
        venue: editingEvent.venue,
        category: editingEvent.category,
        startsAt: toDateTimeLocal(editingEvent.starts_at),
        ticketPrice: String(editingEvent.ticket_price),
        seatsAvailable: String(editingEvent.seats_available),
      });
    } else {
      setForm(INITIAL_FORM);
    }
  }, [editingEvent]);

  const updateField = (field) => (event) => {
    setForm((prev) => ({ ...prev, [field]: event.target.value }));
  };

  const handleSubmit = async (event) => {
    event.preventDefault();
    setError("");
    setSubmitting(true);

    try {
      const startsAtIso = new Date(form.startsAt).toISOString();
      const payload = {
        event_code: form.eventCode.trim(),
        name: form.name.trim(),
        venue: form.venue.trim(),
        category: form.category.trim(),
        starts_at: startsAtIso,
        ticket_price: form.ticketPrice,
        seats_available: Number.parseInt(form.seatsAvailable, 10),
      };

      if (editingEvent) {
        await apiRequest(`/api/events/${editingEvent.id}`, {
          method: "PUT",
          token,
          body: payload,
        });
      } else {
        await apiRequest("/api/events", {
          method: "POST",
          token,
          body: payload,
        });
      }

      setForm(INITIAL_FORM);
      await onEventSaved();
    } catch (err) {
      setError(err.message);
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <section className="rounded-2xl border border-indigo-200/80 bg-white p-6 shadow-sm">
      <div className="mb-4 flex flex-wrap items-center justify-between gap-2 border-b border-slate-100 pb-3">
        <div>
          <span className="inline-block rounded-full bg-indigo-50 px-2.5 py-0.5 text-xs font-semibold text-indigo-700">
            Admin Studio
          </span>
          <h2 className="mt-1 text-lg font-bold text-slate-900">
            {editingEvent ? "Edit Event" : "Create Event"}
          </h2>
        </div>
        {editingEvent && (
          <button
            type="button"
            onClick={onCancelEdit}
            className="focus-ring rounded-xl border border-slate-300 bg-white px-3 py-1.5 text-xs font-semibold text-slate-700 transition hover:bg-slate-100"
          >
            Cancel
          </button>
        )}
      </div>

      {error && (
        <div
          role="alert"
          className="mb-4 rounded-xl border border-rose-200 bg-rose-50 px-3.5 py-2.5 text-sm font-medium text-rose-800"
        >
          {error}
        </div>
      )}

      <form onSubmit={handleSubmit} className="grid gap-4 sm:grid-cols-2">
        <div>
          <label
            htmlFor="event-code"
            className="mb-1 block text-xs font-semibold uppercase tracking-wide text-slate-600"
          >
            Event Code
          </label>
          <input
            id="event-code"
            type="text"
            required
            value={form.eventCode}
            onChange={updateField("eventCode")}
            placeholder="CONF-2027"
            className="focus-ring w-full rounded-xl border border-slate-300 bg-white px-3.5 py-2 text-sm text-slate-900 placeholder:text-slate-400 transition hover:border-slate-400"
          />
        </div>

        <div>
          <label
            htmlFor="event-name"
            className="mb-1 block text-xs font-semibold uppercase tracking-wide text-slate-600"
          >
            Name
          </label>
          <input
            id="event-name"
            type="text"
            required
            value={form.name}
            onChange={updateField("name")}
            placeholder="React Conf"
            className="focus-ring w-full rounded-xl border border-slate-300 bg-white px-3.5 py-2 text-sm text-slate-900 placeholder:text-slate-400 transition hover:border-slate-400"
          />
        </div>

        <div>
          <label
            htmlFor="event-venue"
            className="mb-1 block text-xs font-semibold uppercase tracking-wide text-slate-600"
          >
            Venue
          </label>
          <input
            id="event-venue"
            type="text"
            required
            value={form.venue}
            onChange={updateField("venue")}
            placeholder="Main Arena"
            className="focus-ring w-full rounded-xl border border-slate-300 bg-white px-3.5 py-2 text-sm text-slate-900 placeholder:text-slate-400 transition hover:border-slate-400"
          />
        </div>

        <div>
          <label
            htmlFor="event-category"
            className="mb-1 block text-xs font-semibold uppercase tracking-wide text-slate-600"
          >
            Category
          </label>
          <input
            id="event-category"
            type="text"
            required
            value={form.category}
            onChange={updateField("category")}
            placeholder="Tech"
            className="focus-ring w-full rounded-xl border border-slate-300 bg-white px-3.5 py-2 text-sm text-slate-900 placeholder:text-slate-400 transition hover:border-slate-400"
          />
        </div>

        <div>
          <label
            htmlFor="event-starts-at"
            className="mb-1 block text-xs font-semibold uppercase tracking-wide text-slate-600"
          >
            Starts At
          </label>
          <input
            id="event-starts-at"
            type="datetime-local"
            required
            value={form.startsAt}
            onChange={updateField("startsAt")}
            className="focus-ring w-full rounded-xl border border-slate-300 bg-white px-3.5 py-2 text-sm text-slate-900 transition hover:border-slate-400"
          />
        </div>

        <div>
          <label
            htmlFor="event-ticket-price"
            className="mb-1 block text-xs font-semibold uppercase tracking-wide text-slate-600"
          >
            Ticket Price
          </label>
          <input
            id="event-ticket-price"
            type="number"
            step="0.01"
            min="0"
            required
            value={form.ticketPrice}
            onChange={updateField("ticketPrice")}
            placeholder="49.99"
            className="focus-ring w-full rounded-xl border border-slate-300 bg-white px-3.5 py-2 text-sm text-slate-900 placeholder:text-slate-400 transition hover:border-slate-400"
          />
        </div>

        <div>
          <label
            htmlFor="event-seats"
            className="mb-1 block text-xs font-semibold uppercase tracking-wide text-slate-600"
          >
            Seats Available
          </label>
          <input
            id="event-seats"
            type="number"
            step="1"
            min="0"
            required
            value={form.seatsAvailable}
            onChange={updateField("seatsAvailable")}
            placeholder="150"
            className="focus-ring w-full rounded-xl border border-slate-300 bg-white px-3.5 py-2 text-sm text-slate-900 placeholder:text-slate-400 transition hover:border-slate-400"
          />
        </div>

        <div className="flex items-end">
          <button
            type="submit"
            disabled={submitting}
            className="focus-ring w-full rounded-xl bg-indigo-600 px-4 py-2.5 text-sm font-semibold text-white shadow-sm transition hover:bg-indigo-700 disabled:cursor-not-allowed disabled:opacity-60"
          >
            {submitting
              ? editingEvent
                ? "Updating..."
                : "Creating..."
              : editingEvent
                ? "Update Event"
                : "Create Event"}
          </button>
        </div>
      </form>
    </section>
  );
}
