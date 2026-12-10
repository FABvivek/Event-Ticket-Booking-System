import { useState } from "react";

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

export default function EventForm({ token, onEventCreated }) {
  const [form, setForm] = useState(INITIAL_FORM);
  const [error, setError] = useState("");
  const [submitting, setSubmitting] = useState(false);

  const updateField = (field) => (event) => {
    setForm((prev) => ({ ...prev, [field]: event.target.value }));
  };

  const handleSubmit = async (event) => {
    event.preventDefault();
    setError("");
    setSubmitting(true);

    try {
      const startsAtIso = new Date(form.startsAt).toISOString();
      await apiRequest("/api/events", {
        method: "POST",
        token,
        body: {
          event_code: form.eventCode.trim(),
          name: form.name.trim(),
          venue: form.venue.trim(),
          category: form.category.trim(),
          starts_at: startsAtIso,
          ticket_price: form.ticketPrice,
          seats_available: Number.parseInt(form.seatsAvailable, 10),
        },
      });
      setForm(INITIAL_FORM);
      await onEventCreated();
    } catch (err) {
      setError(err.message);
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <section className="rounded-xl border border-slate-200 bg-white p-6 shadow-sm">
      <h2 className="mb-4 text-lg font-semibold text-slate-900">
        Create Event
      </h2>

      {error && (
        <div
          role="alert"
          className="mb-4 rounded-lg border border-rose-200 bg-rose-50 px-3 py-2 text-sm text-rose-800"
        >
          {error}
        </div>
      )}

      <form onSubmit={handleSubmit} className="grid gap-4 sm:grid-cols-2">
        <div>
          <label
            htmlFor="event-code"
            className="mb-1 block text-sm font-medium text-slate-700"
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
            className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-indigo-500 focus:outline-none focus:ring-2 focus:ring-indigo-200"
          />
        </div>

        <div>
          <label
            htmlFor="event-name"
            className="mb-1 block text-sm font-medium text-slate-700"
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
            className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-indigo-500 focus:outline-none focus:ring-2 focus:ring-indigo-200"
          />
        </div>

        <div>
          <label
            htmlFor="event-venue"
            className="mb-1 block text-sm font-medium text-slate-700"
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
            className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-indigo-500 focus:outline-none focus:ring-2 focus:ring-indigo-200"
          />
        </div>

        <div>
          <label
            htmlFor="event-category"
            className="mb-1 block text-sm font-medium text-slate-700"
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
            className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-indigo-500 focus:outline-none focus:ring-2 focus:ring-indigo-200"
          />
        </div>

        <div>
          <label
            htmlFor="event-starts-at"
            className="mb-1 block text-sm font-medium text-slate-700"
          >
            Starts At
          </label>
          <input
            id="event-starts-at"
            type="datetime-local"
            required
            value={form.startsAt}
            onChange={updateField("startsAt")}
            className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-indigo-500 focus:outline-none focus:ring-2 focus:ring-indigo-200"
          />
        </div>

        <div>
          <label
            htmlFor="event-ticket-price"
            className="mb-1 block text-sm font-medium text-slate-700"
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
            className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-indigo-500 focus:outline-none focus:ring-2 focus:ring-indigo-200"
          />
        </div>

        <div>
          <label
            htmlFor="event-seats"
            className="mb-1 block text-sm font-medium text-slate-700"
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
            className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-indigo-500 focus:outline-none focus:ring-2 focus:ring-indigo-200"
          />
        </div>

        <div className="flex items-end">
          <button
            type="submit"
            disabled={submitting}
            className="w-full rounded-lg bg-indigo-600 px-4 py-2 text-sm font-semibold text-white transition hover:bg-indigo-700 disabled:opacity-60"
          >
            Create Event
          </button>
        </div>
      </form>
    </section>
  );
}
