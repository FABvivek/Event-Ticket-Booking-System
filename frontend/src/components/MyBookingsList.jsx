import { useState } from "react";

import Toast from "./Toast";

function BookingSkeleton() {
  return (
    <div
      aria-hidden="true"
      className="animate-pulse rounded-2xl border border-slate-200 bg-white p-5 shadow-sm"
    >
      <div className="h-5 w-1/2 rounded bg-slate-200" />
      <div className="mt-3 h-4 w-2/3 rounded bg-slate-100" />
      <div className="mt-2 h-4 w-1/3 rounded bg-slate-100" />
    </div>
  );
}

function parseCancelCount(rawValue, maxTickets) {
  const trimmed = rawValue.trim();
  if (!/^\d+$/.test(trimmed)) {
    return null;
  }
  const parsed = Number.parseInt(trimmed, 10);
  if (!Number.isSafeInteger(parsed) || parsed < 1 || parsed > maxTickets) {
    return null;
  }
  return parsed;
}

export default function MyBookingsList({
  bookings,
  loading,
  error,
  onCancelBooking,
  cancellingId = null,
  actionError = "",
  actionNotice = "",
  onDismissNotice,
  onDismissError,
}) {
  const [confirmingId, setConfirmingId] = useState(null);
  const [cancelTicketsInput, setCancelTicketsInput] = useState("1");
  const [cancelValidationError, setCancelValidationError] = useState("");

  if (loading) {
    return (
      <div
        role="status"
        aria-label="Loading your bookings"
        className="grid gap-4 sm:grid-cols-2"
      >
        <BookingSkeleton />
        <BookingSkeleton />
      </div>
    );
  }

  if (error) {
    return <Toast variant="error" message={error} />;
  }

  if (bookings.length === 0) {
    return (
      <div className="space-y-4">
        {actionNotice && (
          <Toast
            variant="success"
            message={actionNotice}
            onDismiss={onDismissNotice}
          />
        )}
        {actionError && (
          <Toast
            variant="error"
            message={actionError}
            onDismiss={onDismissError}
          />
        )}
        <div className="rounded-2xl border border-dashed border-slate-300 bg-white p-10 text-center shadow-sm">
          <p className="text-base font-semibold text-slate-800">
            You have no bookings yet.
          </p>
          <p className="mt-1 text-sm text-slate-500">
            Browse upcoming events to reserve your first tickets.
          </p>
        </div>
      </div>
    );
  }

  const now = new Date();

  return (
    <div className="space-y-4">
      {actionNotice && (
        <Toast
          variant="success"
          message={actionNotice}
          onDismiss={onDismissNotice}
        />
      )}
      {actionError && (
        <Toast
          variant="error"
          message={actionError}
          onDismiss={onDismissError}
        />
      )}

      <div className="grid gap-4 sm:grid-cols-2">
        {bookings.map((booking) => {
          const isPast = new Date(booking.event_starts_at) <= now;
          const canCancel = booking.status === "confirmed" && !isPast;
          const isCancelled = booking.status === "cancelled";
          const isConfirming = confirmingId === booking.id;
          const isCancelling = cancellingId === booking.id;

          return (
            <article
              key={booking.id}
              className="flex flex-col justify-between overflow-hidden rounded-2xl border border-slate-200 bg-white shadow-sm transition hover:shadow-md"
            >
              <div>
                <div className="flex items-start justify-between gap-2 border-b border-slate-100 bg-slate-50 px-5 py-3.5">
                  <div>
                    <p className="font-mono text-xs text-slate-500">
                      Booking #{booking.id}
                    </p>
                    <h3 className="mt-0.5 text-base font-bold text-slate-900">
                      {booking.event_name}
                    </h3>
                  </div>
                  <div className="flex flex-col items-end gap-1">
                    <span
                      className={`rounded-full px-2.5 py-0.5 text-xs font-semibold uppercase ${
                        isCancelled
                          ? "bg-rose-50 text-rose-700"
                          : "bg-emerald-50 text-emerald-700"
                      }`}
                    >
                      {booking.status}
                    </span>
                    <span className="text-[11px] font-medium text-slate-500">
                      {isPast ? "Past event" : "Upcoming"}
                    </span>
                  </div>
                </div>

                <dl className="space-y-2 p-5 text-sm text-slate-600">
                  <div>
                    <dt className="inline font-medium text-slate-700">
                      Event Starts:{" "}
                    </dt>
                    <dd className="inline">
                      {new Date(booking.event_starts_at).toLocaleString()}
                    </dd>
                  </div>
                  <div>
                    <dt className="inline font-medium text-slate-700">
                      Booked At:{" "}
                    </dt>
                    <dd className="inline">
                      {new Date(booking.booked_at).toLocaleString()}
                    </dd>
                  </div>
                  <div className="flex items-center justify-between border-t border-slate-100 pt-3 font-semibold text-slate-900">
                    <span>{booking.tickets} ticket(s)</span>
                    <span className="text-indigo-700">
                      Total: ${booking.total_price}
                    </span>
                  </div>
                </dl>
              </div>

              {canCancel && onCancelBooking && (
                <div className="border-t border-slate-100 bg-slate-50/70 px-5 py-3.5">
                  {isConfirming ? (
                    <form
                      noValidate
                      onSubmit={async (e) => {
                        e.preventDefault();
                        const parsed = parseCancelCount(
                          cancelTicketsInput,
                          booking.tickets
                        );
                        if (parsed === null) {
                          setCancelValidationError(
                            `Please enter a whole number of tickets between 1 and ${booking.tickets}.`
                          );
                          return;
                        }
                        setCancelValidationError("");
                        const ok = await onCancelBooking(booking, parsed);
                        if (ok) {
                          setConfirmingId(null);
                          setCancelValidationError("");
                        }
                      }}
                      className="space-y-2.5"
                    >
                      <p className="text-xs font-medium text-slate-700">
                        Choose how many tickets to cancel (out of{" "}
                        {booking.tickets}):
                      </p>
                      <div>
                        <label
                          htmlFor={`cancel-tickets-${booking.id}`}
                          className="mb-1 block text-xs font-semibold text-slate-700"
                        >
                          Tickets to cancel
                        </label>
                        <input
                          id={`cancel-tickets-${booking.id}`}
                          type="number"
                          min={1}
                          max={booking.tickets}
                          step={1}
                          disabled={isCancelling}
                          value={cancelTicketsInput}
                          onChange={(e) => {
                            setCancelTicketsInput(e.target.value);
                            if (cancelValidationError) {
                              setCancelValidationError("");
                            }
                          }}
                          className="focus-ring w-full rounded-lg border border-slate-300 bg-white px-2.5 py-1.5 text-sm text-slate-900 disabled:bg-slate-100"
                        />
                      </div>
                      {cancelValidationError && (
                        <p
                          role="alert"
                          className="text-xs font-medium text-rose-700"
                        >
                          {cancelValidationError}
                        </p>
                      )}
                      <div className="flex flex-wrap gap-2">
                        <button
                          type="submit"
                          disabled={isCancelling}
                          className="focus-ring rounded-xl bg-rose-600 px-3.5 py-1.5 text-xs font-semibold text-white shadow-sm transition hover:bg-rose-700 disabled:cursor-not-allowed disabled:opacity-60"
                        >
                          {isCancelling ? "Cancelling..." : "Confirm Cancel"}
                        </button>
                        <button
                          type="button"
                          disabled={isCancelling}
                          onClick={() => {
                            setConfirmingId(null);
                            setCancelValidationError("");
                          }}
                          className="focus-ring rounded-xl border border-slate-300 bg-white px-3.5 py-1.5 text-xs font-medium text-slate-700 transition hover:bg-slate-100 disabled:cursor-not-allowed disabled:opacity-60"
                        >
                          Keep Booking
                        </button>
                      </div>
                    </form>
                  ) : (
                    <button
                      type="button"
                      onClick={() => {
                        setConfirmingId(booking.id);
                        setCancelTicketsInput(String(booking.tickets));
                        setCancelValidationError("");
                      }}
                      className="focus-ring rounded-xl border border-rose-200 bg-white px-3.5 py-1.5 text-xs font-semibold text-rose-700 transition hover:bg-rose-50"
                    >
                      Cancel Booking
                    </button>
                  )}
                </div>
              )}
            </article>
          );
        })}
      </div>
    </div>
  );
}
