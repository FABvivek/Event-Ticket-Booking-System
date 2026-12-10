import { useEffect } from "react";

export default function EventDetailsModal({ event, onClose, onBookClick }) {
  useEffect(() => {
    if (!event) {
      return undefined;
    }
    const handleKeyDown = (e) => {
      if (e.key === "Escape") {
        onClose();
      }
    };
    window.addEventListener("keydown", handleKeyDown);
    return () => window.removeEventListener("keydown", handleKeyDown);
  }, [event, onClose]);

  if (!event) {
    return null;
  }

  const isSoldOut = event.seats_available === 0;
  const hasStarted = new Date(event.starts_at) <= new Date();

  return (
    <div
      className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/50 p-4 backdrop-blur-sm"
      onClick={onClose}
    >
      <div
        role="dialog"
        aria-modal="true"
        aria-labelledby="event-details-title"
        onClick={(e) => e.stopPropagation()}
        className="w-full max-w-lg overflow-hidden rounded-2xl border border-slate-200 bg-white shadow-xl"
      >
        <div className="bg-gradient-to-r from-indigo-600 to-violet-600 px-6 py-5 text-white">
          <div className="flex items-start justify-between gap-3">
            <div>
              <span className="inline-block rounded-full bg-white/20 px-2.5 py-0.5 text-xs font-semibold tracking-wide">
                {event.category}
              </span>
              <h3
                id="event-details-title"
                className="mt-2 text-xl font-bold leading-snug"
              >
                {event.name}
              </h3>
            </div>
            <button
              type="button"
              onClick={onClose}
              aria-label="Close event details"
              className="focus-ring rounded-lg bg-white/15 px-2.5 py-1 text-sm font-semibold text-white transition hover:bg-white/25"
            >
              ✕
            </button>
          </div>
          <p className="mt-1 font-mono text-xs text-indigo-100">
            Reference #{event.id} · {event.event_code}
          </p>
        </div>

        <div className="space-y-4 p-6">
          <dl className="grid gap-3 rounded-xl bg-slate-50 p-4 text-sm sm:grid-cols-2">
            <div>
              <dt className="text-xs font-medium uppercase tracking-wide text-slate-500">
                Venue
              </dt>
              <dd className="mt-0.5 font-semibold text-slate-900">
                {event.venue}
              </dd>
            </div>
            <div>
              <dt className="text-xs font-medium uppercase tracking-wide text-slate-500">
                Date &amp; Time
              </dt>
              <dd className="mt-0.5 font-semibold text-slate-900">
                {new Date(event.starts_at).toLocaleString()}
              </dd>
            </div>
            <div>
              <dt className="text-xs font-medium uppercase tracking-wide text-slate-500">
                Ticket Price
              </dt>
              <dd className="mt-0.5 text-base font-bold text-indigo-700">
                ${event.ticket_price}
              </dd>
            </div>
            <div>
              <dt className="text-xs font-medium uppercase tracking-wide text-slate-500">
                Availability
              </dt>
              <dd className="mt-0.5 font-semibold text-slate-900">
                {isSoldOut
                  ? "No seats remaining"
                  : `${event.seats_available} seats available`}
              </dd>
            </div>
          </dl>

          <div className="flex flex-wrap justify-end gap-2 pt-2">
            <button
              type="button"
              onClick={onClose}
              className="focus-ring rounded-lg border border-slate-300 bg-white px-4 py-2 text-sm font-medium text-slate-700 transition hover:bg-slate-100"
            >
              Close
            </button>
            <button
              type="button"
              disabled={isSoldOut || hasStarted}
              onClick={() => {
                onClose();
                onBookClick?.(event.id);
              }}
              className="focus-ring rounded-lg bg-indigo-600 px-4 py-2 text-sm font-semibold text-white transition hover:bg-indigo-700 disabled:cursor-not-allowed disabled:opacity-50"
            >
              {hasStarted
                ? "Event Started"
                : isSoldOut
                  ? "Unavailable"
                  : "Proceed to Book"}
            </button>
          </div>
        </div>
      </div>
    </div>
  );
}
