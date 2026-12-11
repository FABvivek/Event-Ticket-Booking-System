import { useState } from "react";

import EventDetailsModal from "./EventDetailsModal";
import Toast from "./Toast";

const BANNER_GRADIENTS = [
  "from-indigo-600 to-violet-600",
  "from-sky-600 to-indigo-600",
  "from-emerald-600 to-teal-600",
  "from-rose-600 to-pink-600",
  "from-amber-600 to-orange-600",
];

function getBannerGradient(category) {
  const label = category || "";
  let hash = 0;
  for (let i = 0; i < label.length; i += 1) {
    hash = (hash + label.charCodeAt(i)) % BANNER_GRADIENTS.length;
  }
  return BANNER_GRADIENTS[hash];
}

function parsePositiveInt(rawValue) {
  const trimmed = rawValue.trim();
  if (!/^\d+$/.test(trimmed)) {
    return null;
  }
  const parsed = Number.parseInt(trimmed, 10);
  if (!Number.isSafeInteger(parsed) || parsed < 1) {
    return null;
  }
  return parsed;
}

function EventCardSkeleton() {
  return (
    <div
      aria-hidden="true"
      className="animate-pulse overflow-hidden rounded-2xl border border-slate-200 bg-white shadow-sm"
    >
      <div className="h-24 bg-slate-200" />
      <div className="space-y-3 p-5">
        <div className="h-5 w-2/3 rounded bg-slate-200" />
        <div className="h-4 w-1/2 rounded bg-slate-100" />
        <div className="h-4 w-3/4 rounded bg-slate-100" />
        <div className="h-9 w-full rounded-xl bg-slate-200" />
      </div>
    </div>
  );
}

export default function EventsList({
  events,
  loading,
  error,
  isAdmin = false,
  onEdit,
  onDelete,
  onBook,
  onAddSeats,
  onViewBookings,
  actionError = "",
  actionNotice = "",
  onDismissNotice,
  onDismissError,
  deletingId = null,
  bookingId = null,
  addingSeatsId = null,
}) {
  const [activeBookingEventId, setActiveBookingEventId] = useState(null);
  const [ticketInput, setTicketInput] = useState("1");
  const [validationError, setValidationError] = useState("");

  const [activeAddSeatsEventId, setActiveAddSeatsEventId] = useState(null);
  const [seatsInput, setSeatsInput] = useState("10");
  const [seatsValidationError, setSeatsValidationError] = useState("");

  const [selectedEvent, setSelectedEvent] = useState(null);

  if (loading) {
    return (
      <div
        role="status"
        aria-label="Loading upcoming events"
        className="grid gap-5 sm:grid-cols-2"
      >
        <EventCardSkeleton />
        <EventCardSkeleton />
      </div>
    );
  }

  if (error) {
    return <Toast variant="error" message={error} />;
  }

  if (events.length === 0) {
    return (
      <div className="rounded-2xl border border-dashed border-slate-300 bg-white p-10 text-center shadow-sm">
        <p className="text-base font-semibold text-slate-800">
          No upcoming events found.
        </p>
        <p className="mt-1 text-sm text-slate-500">
          Try adjusting your search filters or check back soon for new events.
        </p>
      </div>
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

  const openAddSeatsForm = (eventId) => {
    setActiveAddSeatsEventId(eventId);
    setSeatsInput("10");
    setSeatsValidationError("");
  };

  const closeAddSeatsForm = () => {
    setActiveAddSeatsEventId(null);
    setSeatsInput("10");
    setSeatsValidationError("");
  };

  const handleBookSubmit = async (e, evt) => {
    e.preventDefault();
    const parsed = parsePositiveInt(ticketInput);
    if (parsed === null) {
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

  const handleAddSeatsSubmit = async (e, evt) => {
    e.preventDefault();
    const parsed = parsePositiveInt(seatsInput);
    if (parsed === null) {
      setSeatsValidationError(
        "Please enter a whole number of seats (at least 1)."
      );
      return;
    }

    setSeatsValidationError("");
    const succeeded = await onAddSeats?.(evt, parsed);
    if (succeeded) {
      closeAddSeatsForm();
    }
  };

  return (
    <div className="space-y-4">
      <Toast
        variant="success"
        message={actionNotice}
        onDismiss={onDismissNotice}
      />
      <Toast
        variant="error"
        message={actionError}
        onDismiss={onDismissError}
      />

      <div className="grid gap-5 sm:grid-cols-2">
        {events.map((evt) => {
          const isSoldOut = evt.seats_available === 0;
          const isLimited = !isSoldOut && evt.seats_available <= 10;
          const hasStarted = new Date(evt.starts_at) <= new Date();
          const isBooking = bookingId === evt.id;
          const isAddingSeats = addingSeatsId === evt.id;
          const isEditingBooking = activeBookingEventId === evt.id;
          const isEditingSeats = activeAddSeatsEventId === evt.id;
          const previewTickets = parsePositiveInt(ticketInput);

          return (
            <article
              key={evt.id}
              className="flex flex-col overflow-hidden rounded-2xl border border-slate-200 bg-white shadow-sm transition hover:-translate-y-0.5 hover:shadow-md"
            >
              <div
                className={`bg-gradient-to-r ${getBannerGradient(
                  evt.category
                )} px-5 py-4 text-white`}
              >
                <div className="flex items-start justify-between gap-2">
                  <span className="inline-block rounded-full bg-white/20 px-2.5 py-0.5 text-xs font-semibold tracking-wide">
                    {evt.category}
                  </span>
                  <span className="rounded bg-black/20 px-2 py-0.5 font-mono text-xs text-white/95">
                    #{evt.id} · {evt.event_code}
                  </span>
                </div>
                <h3 className="mt-2 text-lg font-bold leading-snug">
                  {evt.name}
                </h3>
              </div>

              <div className="flex flex-1 flex-col p-5">
                <dl className="space-y-2 text-sm text-slate-600">
                  <div className="flex items-center gap-2">
                    <dt className="font-medium text-slate-700">Venue:</dt>
                    <dd className="truncate">{evt.venue}</dd>
                  </div>
                  <div className="flex items-center gap-2">
                    <dt className="font-medium text-slate-700">Starts:</dt>
                    <dd>{new Date(evt.starts_at).toLocaleString()}</dd>
                  </div>
                </dl>

                <div className="mt-4 flex items-center justify-between border-t border-slate-100 pt-3">
                  <span className="text-lg font-bold text-slate-900">
                    ${evt.ticket_price}
                  </span>
                  {isSoldOut ? (
                    <span className="rounded-full bg-slate-100 px-2.5 py-0.5 text-xs font-semibold text-slate-600">
                      Sold out
                    </span>
                  ) : isLimited ? (
                    <span className="rounded-full bg-amber-50 px-2.5 py-0.5 text-xs font-semibold text-amber-800">
                      Limited · {evt.seats_available} seats available
                    </span>
                  ) : (
                    <span className="rounded-full bg-emerald-50 px-2.5 py-0.5 text-xs font-semibold text-emerald-700">
                      {evt.seats_available} seats available
                    </span>
                  )}
                </div>

                <div className="mt-4 border-t border-slate-100 pt-3">
                  {!isEditingBooking ? (
                    <div className="flex gap-2">
                      <button
                        type="button"
                        disabled={isSoldOut || hasStarted || isBooking}
                        onClick={() => openBookingForm(evt.id)}
                        className="focus-ring flex-1 rounded-xl bg-indigo-600 px-3 py-2 text-xs font-semibold text-white shadow-sm transition hover:bg-indigo-700 disabled:cursor-not-allowed disabled:opacity-50"
                      >
                        Book
                      </button>
                      <button
                        type="button"
                        onClick={() => setSelectedEvent(evt)}
                        className="focus-ring rounded-xl border border-slate-300 bg-white px-3 py-2 text-xs font-semibold text-slate-700 transition hover:bg-slate-100"
                      >
                        Details
                      </button>
                    </div>
                  ) : (
                    <form
                      noValidate
                      onSubmit={(e) => handleBookSubmit(e, evt)}
                      className="space-y-2.5 rounded-xl bg-slate-50 p-3"
                    >
                      <div>
                        <label
                          htmlFor={`book-tickets-${evt.id}`}
                          className="mb-1 block text-xs font-semibold text-slate-700"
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
                          className="focus-ring w-full rounded-lg border border-slate-300 bg-white px-2.5 py-1.5 text-sm text-slate-900 disabled:bg-slate-100"
                        />
                      </div>
                      {previewTickets !== null && (
                        <p className="text-xs font-medium text-slate-600">
                          Estimated total:{" "}
                          <span className="font-bold text-slate-900">
                            $
                            {(
                              Number(evt.ticket_price) * previewTickets
                            ).toFixed(2)}
                          </span>
                        </p>
                      )}
                      {validationError && (
                        <p
                          role="alert"
                          className="text-xs font-medium text-rose-700"
                        >
                          {validationError}
                        </p>
                      )}
                      <div className="flex gap-2">
                        <button
                          type="submit"
                          disabled={isBooking}
                          className="focus-ring flex-1 rounded-lg bg-indigo-600 px-3 py-1.5 text-xs font-semibold text-white transition hover:bg-indigo-700 disabled:opacity-50"
                        >
                          {isBooking ? "Booking..." : "Confirm Booking"}
                        </button>
                        <button
                          type="button"
                          disabled={isBooking}
                          onClick={closeBookingForm}
                          className="focus-ring rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-xs font-medium text-slate-700 transition hover:bg-slate-100 disabled:opacity-50"
                        >
                          Cancel
                        </button>
                      </div>
                    </form>
                  )}
                </div>

                {isAdmin && (
                  <div className="mt-3 space-y-2 border-t border-slate-100 pt-3">
                    <div className="flex flex-wrap gap-2">
                      <button
                        type="button"
                        onClick={() => onEdit?.(evt)}
                        className="focus-ring rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-xs font-medium text-slate-700 transition hover:bg-slate-100"
                      >
                        Edit
                      </button>
                      <button
                        type="button"
                        onClick={() => openAddSeatsForm(evt.id)}
                        className="focus-ring rounded-lg border border-indigo-200 bg-indigo-50 px-3 py-1.5 text-xs font-medium text-indigo-700 transition hover:bg-indigo-100"
                      >
                        Add Seats
                      </button>
                      <button
                        type="button"
                        onClick={() => onViewBookings?.(evt)}
                        className="focus-ring rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-xs font-medium text-slate-700 transition hover:bg-slate-100"
                      >
                        View bookings
                      </button>
                      <button
                        type="button"
                        disabled={deletingId === evt.id}
                        onClick={() => onDelete?.(evt.id)}
                        className="focus-ring rounded-lg border border-rose-200 bg-rose-50 px-3 py-1.5 text-xs font-medium text-rose-700 transition hover:bg-rose-100 disabled:opacity-60"
                      >
                        Delete
                      </button>
                    </div>

                    {isEditingSeats && (
                      <form
                        noValidate
                        onSubmit={(e) => handleAddSeatsSubmit(e, evt)}
                        className="space-y-2 rounded-xl bg-slate-50 p-3"
                      >
                        <div>
                          <label
                            htmlFor={`add-seats-${evt.id}`}
                            className="mb-1 block text-xs font-medium text-slate-700"
                          >
                            Seats to Add
                          </label>
                          <input
                            id={`add-seats-${evt.id}`}
                            type="text"
                            inputMode="numeric"
                            disabled={isAddingSeats}
                            value={seatsInput}
                            onChange={(e) => {
                              setSeatsInput(e.target.value);
                              if (seatsValidationError) {
                                setSeatsValidationError("");
                              }
                            }}
                            className="focus-ring w-full rounded-lg border border-slate-300 bg-white px-2.5 py-1 text-sm disabled:bg-slate-100"
                          />
                        </div>
                        {seatsValidationError && (
                          <p
                            role="alert"
                            className="text-xs font-medium text-rose-700"
                          >
                            {seatsValidationError}
                          </p>
                        )}
                        <div className="flex gap-2">
                          <button
                            type="submit"
                            disabled={isAddingSeats}
                            className="focus-ring flex-1 rounded-lg bg-indigo-600 px-3 py-1.5 text-xs font-semibold text-white transition hover:bg-indigo-700 disabled:opacity-50"
                          >
                            Confirm Seats
                          </button>
                          <button
                            type="button"
                            disabled={isAddingSeats}
                            onClick={closeAddSeatsForm}
                            className="focus-ring rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-xs font-medium text-slate-700 transition hover:bg-slate-100 disabled:opacity-50"
                          >
                            Cancel
                          </button>
                        </div>
                      </form>
                    )}
                  </div>
                )}
              </div>
            </article>
          );
        })}
      </div>

      <EventDetailsModal
        event={selectedEvent}
        onClose={() => setSelectedEvent(null)}
        onBookClick={(eventId) => openBookingForm(eventId)}
      />
    </div>
  );
}
