import { useEffect } from "react";

import Toast from "./Toast";

export default function EventBookingsModal({
  event,
  data,
  loading = false,
  error = "",
  onClose,
}) {
  useEffect(() => {
    if (!event) {
      return undefined;
    }
    const handleKeyDown = (e) => {
      if (e.key === "Escape") {
        onClose?.();
      }
    };
    window.addEventListener("keydown", handleKeyDown);
    return () => window.removeEventListener("keydown", handleKeyDown);
  }, [event, onClose]);

  if (!event) {
    return null;
  }

  return (
    <div
      className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/50 p-4 backdrop-blur-sm"
      onClick={onClose}
    >
      <div
        role="dialog"
        aria-modal="true"
        aria-labelledby="event-bookings-title"
        onClick={(e) => e.stopPropagation()}
        className="flex max-h-[85vh] w-full max-w-3xl flex-col overflow-hidden rounded-2xl border border-slate-200 bg-white shadow-xl"
      >
        <div className="flex items-start justify-between gap-3 border-b border-slate-100 bg-slate-50 px-6 py-4">
          <div>
            <p className="font-mono text-xs text-slate-500">
              #{event.id} · {event.event_code}
            </p>
            <h3
              id="event-bookings-title"
              className="mt-0.5 text-lg font-bold text-slate-900"
            >
              Bookings for {event.name}
            </h3>
          </div>
          <button
            type="button"
            onClick={onClose}
            className="focus-ring rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-xs font-semibold text-slate-700 transition hover:bg-slate-100"
          >
            Close
          </button>
        </div>

        <div className="overflow-y-auto p-6">
          {loading ? (
            <div
              role="status"
              className="rounded-xl border border-slate-200 bg-slate-50 p-6 text-center text-sm font-medium text-slate-600"
            >
              Loading event bookings...
            </div>
          ) : error ? (
            <Toast variant="error" message={error} />
          ) : data ? (
            <div className="space-y-4">
              <div className="flex flex-wrap items-center justify-between gap-2 rounded-xl border border-indigo-100 bg-indigo-50/70 px-4 py-3">
                <p className="text-sm font-semibold text-indigo-950">
                  {`Total confirmed tickets: ${data.total_confirmed_tickets}`}
                </p>
                <span className="text-xs font-medium text-indigo-700">
                  {data.bookings.length} booking record(s)
                </span>
              </div>

              {data.bookings.length === 0 ? (
                <div className="rounded-xl border border-dashed border-slate-300 bg-slate-50 p-8 text-center">
                  <p className="text-sm font-semibold text-slate-800">
                    No bookings for this event yet.
                  </p>
                </div>
              ) : (
                <div className="overflow-x-auto rounded-xl border border-slate-200">
                  <table className="w-full border-collapse text-left text-sm">
                    <thead className="border-b border-slate-200 bg-slate-50 text-xs font-semibold uppercase tracking-wide text-slate-600">
                      <tr>
                        <th className="px-4 py-3">Email</th>
                        <th className="px-4 py-3">Tickets</th>
                        <th className="px-4 py-3">Total Price</th>
                        <th className="px-4 py-3">Booked At</th>
                        <th className="px-4 py-3">Status</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-slate-100 bg-white">
                      {data.bookings.map((booking) => {
                        const isCancelled = booking.status === "cancelled";
                        return (
                          <tr key={booking.id} className="hover:bg-slate-50/70">
                            <td className="px-4 py-3 font-medium text-slate-900">
                              {booking.user_email}
                            </td>
                            <td className="px-4 py-3 text-slate-700">
                              {booking.tickets}
                            </td>
                            <td className="px-4 py-3 font-medium text-slate-900">
                              ${booking.total_price}
                            </td>
                            <td className="px-4 py-3 text-xs text-slate-600">
                              {new Date(booking.booked_at).toLocaleString()}
                            </td>
                            <td className="px-4 py-3">
                              <span
                                className={`inline-block rounded-full px-2.5 py-0.5 text-xs font-semibold uppercase ${
                                  isCancelled
                                    ? "bg-rose-50 text-rose-700"
                                    : "bg-emerald-50 text-emerald-700"
                                }`}
                              >
                                {booking.status}
                              </span>
                            </td>
                          </tr>
                        );
                      })}
                    </tbody>
                  </table>
                </div>
              )}
            </div>
          ) : null}
        </div>
      </div>
    </div>
  );
}
