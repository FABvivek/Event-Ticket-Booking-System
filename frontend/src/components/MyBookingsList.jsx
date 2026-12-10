export default function MyBookingsList({ bookings, loading, error }) {
  if (loading) {
    return (
      <p className="rounded-xl border border-slate-200 bg-white p-6 text-sm text-slate-600">
        Loading your bookings...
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

  if (bookings.length === 0) {
    return (
      <p className="rounded-xl border border-slate-200 bg-white p-6 text-sm text-slate-600">
        You have no bookings yet.
      </p>
    );
  }

  return (
    <div className="grid gap-4 sm:grid-cols-2">
      {bookings.map((booking) => (
        <article
          key={booking.id}
          className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm"
        >
          <div className="mb-2 flex items-start justify-between gap-2">
            <h3 className="text-lg font-semibold text-slate-900">
              {booking.event_name}
            </h3>
            <span className="rounded bg-emerald-50 px-2 py-0.5 text-xs font-semibold uppercase text-emerald-700">
              {booking.status}
            </span>
          </div>

          <dl className="mt-3 space-y-1 text-sm text-slate-600">
            <div>
              <dt className="inline font-medium text-slate-700">
                Event Starts:{" "}
              </dt>
              <dd className="inline">
                {new Date(booking.event_starts_at).toLocaleString()}
              </dd>
            </div>
            <div>
              <dt className="inline font-medium text-slate-700">Booked At: </dt>
              <dd className="inline">
                {new Date(booking.booked_at).toLocaleString()}
              </dd>
            </div>
            <div className="flex items-center justify-between pt-2 font-medium text-slate-900">
              <span>{booking.tickets} ticket(s)</span>
              <span>Total: ${booking.total_price}</span>
            </div>
          </dl>
        </article>
      ))}
    </div>
  );
}
