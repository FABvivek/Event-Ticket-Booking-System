export default function EventsList({ events, loading, error }) {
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

  return (
    <div className="grid gap-4 sm:grid-cols-2">
      {events.map((evt) => (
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
              {evt.event_code}
            </span>
          </div>

          <dl className="mt-3 space-y-1 text-sm text-slate-600">
            <div>
              <dt className="inline font-medium text-slate-700">Venue: </dt>
              <dd className="inline">{evt.venue}</dd>
            </div>
            <div>
              <dt className="inline font-medium text-slate-700">Starts: </dt>
              <dd className="inline">
                {new Date(evt.starts_at).toLocaleString()}
              </dd>
            </div>
            <div className="flex justify-between pt-2 font-medium text-slate-900">
              <span>${evt.ticket_price}</span>
              <span>{evt.seats_available} seats available</span>
            </div>
          </dl>
        </article>
      ))}
    </div>
  );
}
