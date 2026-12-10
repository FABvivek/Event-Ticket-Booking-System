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

export default function MyBookingsList({ bookings, loading, error }) {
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
      <div className="rounded-2xl border border-dashed border-slate-300 bg-white p-10 text-center shadow-sm">
        <p className="text-base font-semibold text-slate-800">
          You have no bookings yet.
        </p>
        <p className="mt-1 text-sm text-slate-500">
          Browse upcoming events to reserve your first tickets.
        </p>
      </div>
    );
  }

  const now = new Date();

  return (
    <div className="grid gap-4 sm:grid-cols-2">
      {bookings.map((booking) => {
        const isPast = new Date(booking.event_starts_at) <= now;

        return (
          <article
            key={booking.id}
            className="overflow-hidden rounded-2xl border border-slate-200 bg-white shadow-sm transition hover:shadow-md"
          >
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
                <span className="rounded-full bg-emerald-50 px-2.5 py-0.5 text-xs font-semibold uppercase text-emerald-700">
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
          </article>
        );
      })}
    </div>
  );
}
