import { useState } from "react";

export default function EventsList({
  events,
  loading,
  error,
  isAdmin = false,
  onEdit,
  onDelete,
  onBook,
  actionError = "",
  actionNotice = "",
  deletingId = null,
  bookingId = null,
}) {
  const [activeBookingEventId, setActiveBookingEventId] = useState(null);
  const [ticketInput, setTicketInput] = useState("1");
  const [validationError, setValidationError] = useState("");

  if (loading) {
    return (
      <p className="rounded-xl border border-slate-200 bg-white p-6 text-sm text-slate-600">
        Loading upcoming events...
      </p>
    );
  }

  if (error) {
    return (
      <div
        role="alert"
        className="rounded-xl border border-rose-200 bg-rose-50 p-4 text-sm text-rose-800"
      >
        {error}
      </div>
    );
  }

  if (events.length === 0) {
    return (
      <p className="rounded-xl border border-slate-200 bg-white p-6 text-sm text-slate-600">
        No upcoming events found.
      </p>
    );
  }

  const openBookingForm = (eventId) => {
    setActiveBookingEventId(eventId);
    setTicketInput("1");
    setValidationError("");
  };

  const closeBookingForm = () => {
    setActiveBookingEventId(null);
    setTicketInput("1");
    setValidationError("");
  };

  const handleBookSubmit = async (e, evt) => {
    e.preventDefault();
    const trimmed = ticketInput.trim();
    if (!/^\d+$/.test(trimmed)) {
      setValidationError(
        "Please enter a whole number of tickets (at least 1)."
      );
      return;
    }

    const parsed = Number.parseInt(trimmed, 10);
    if (!Number.isSafeInteger(parsed) || parsed < 1) {
      setValidationError(
        "Please enter a whole number of tickets (at least 1)."
      );
      return;
    }

    setValidationError("");
    const succeeded = await onBook?.(evt, parsed);
    if (succeeded) {
      closeBookingForm();
    }
  };

  return (
    <div className="space-y-4">
      {actionNotice && (
        <div
          role="status"
          className="rounded-xl border border-emerald-200 bg-emerald-50 p-4 text-sm text-emerald-800"
        >
          {actionNotice}
        </div>
      )}

      {actionError && (
        <div
          role="alert"
          className="rounded-xl border border-rose-200 bg-rose-50 p-4 text-sm text-rose-800"
        >
          {actionError}
        </div>
      )}

      <div className="grid gap-4 sm:grid-cols-2">
        {events.map((evt) => {
          const isSoldOut = evt.seats_available === 0;
          const isBooking = bookingId === evt.id;
          const isEditingBooking = activeBookingEventId === evt.id;

          return (
            <article
              key={evt.id}
              className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm"
            >
              <div className="mb-2 flex items-start justify-between gap-2">
                <div>
                  <span className="inline-block rounded bg-indigo-50 px-2 py-0.5 text-xs font-medium text-indigo-700">
                    {evt.category}
                  </span>
                  <h3 className="mt-1 text-lg font-semibold text-slate-900">
                    {evt.name}
                  </h3>
                </div>
                <span className="text-xs font-mono text-slate-500">
                  #{evt.id} · {evt.event_code}
                </span>
              </div>

              <dl className="mt-3 space-y-1 text-sm text-slate-600">
                <div>
                  <dt className="inline font-medium text-slate-700">Venue: </dt>
                  <dd className="inline">{evt.venue}</dd>
                </div>
                <div>
                  <dt className="inline font-medium text-slate-700">
                    Starts:{" "}
                  </dt>
                  <dd className="inline">
                    {new Date(evt.starts_at).toLocaleString()}
                  </dd>
                </div>
                <div className="flex items-center justify-between pt-2 font-medium text-slate-900">
                  <span>${evt.ticket_price}</span>
                  {isSoldOut ? (
                    <span className="rounded bg-slate-100 px-2 py-0.5 text-xs font-semibold text-slate-600">
                      Sold out
                    </span>
                  ) : (
                    <span>{evt.seats_available} seats available</span>
                  )}
                </div>
              </dl>

              <div className="mt-4 border-t border-slate-100 pt-3">
                {!isEditingBooking ? (
                  <button
                    type="button"
                    disabled={isSoldOut || isBooking}
                    onClick={() => openBookingForm(evt.id)}
                    className="w-full rounded-lg bg-indigo-600 px-3 py-1.5 text-xs font-semibold text-white transition hover:bg-indigo-700 disabled:cursor-not-allowed disabled:opacity-50"
                  >
                    Book
                  </button>
                ) : (
                  <form
                    noValidate
                    onSubmit={(e) => handleBookSubmit(e, evt)}
                    className="space-y-2"
                  >
                    <div>
                      <label
                        htmlFor={`book-tickets-${evt.id}`}
                        className="mb-1 block text-xs font-medium text-slate-700"
                      >
                        Tickets
                      </label>
                      <input
                        id={`book-tickets-${evt.id}`}
                        type="text"
                        inputMode="numeric"
                        disabled={isBooking}
                        value={ticketInput}
                        onChange={(e) => {
                          setTicketInput(e.target.value);
                          if (validationError) {
                            setValidationError("");
                          }
                        }}
                        className="w-full rounded-lg border border-slate-300 px-2.5 py-1 text-sm focus:border-indigo-500 focus:outline-none focus:ring-2 focus:ring-indigo-200 disabled:bg-slate-100"
                      />
                    </div>
                    {validationError && (
                      <p role="alert" className="text-xs text-rose-700">
                        {validationError}
                      </p>
                    )}
                    <div className="flex gap-2">
                      <button
                        type="submit"
                        disabled={isBooking}
                        className="flex-1 rounded-lg bg-indigo-600 px-3 py-1.5 text-xs font-semibold text-white transition hover:bg-indigo-700 disabled:opacity-50"
                      >
                        Confirm Booking
                      </button>
                      <button
                        type="button"
                        disabled={isBooking}
                        onClick={closeBookingForm}
                        className="rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-xs font-medium text-slate-700 transition hover:bg-slate-100 disabled:opacity-50"
                      >
                        Cancel
                      </button>
                    </div>
                  </form>
                )}
              </div>

              {isAdmin && (
                <div className="mt-3 flex gap-2 border-t border-slate-100 pt-3">
                  <button
                    type="button"
                    onClick={() => onEdit?.(evt)}
                    className="rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-xs font-medium text-slate-700 transition hover:bg-slate-100"
                  >
                    Edit
                  </button>
                  <button
                    type="button"
                    disabled={deletingId === evt.id}
                    onClick={() => onDelete?.(evt.id)}
                    className="rounded-lg border border-rose-200 bg-rose-50 px-3 py-1.5 text-xs font-medium text-rose-700 transition hover:bg-rose-100 disabled:opacity-60"
                  >
                    Delete
                  </button>
                </div>
              )}
            </article>
          );
        })}
      </div>
    </div>
  );
}
