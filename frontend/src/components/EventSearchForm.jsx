import { useState } from "react";

const INITIAL_FILTERS = {
  name: "",
  venue: "",
  category: "",
  date_from: "",
  date_to: "",
  min_price: "",
  max_price: "",
};

const SEARCH_BASES = [
  { id: "name", label: "Name", fields: ["name"] },
  { id: "venue", label: "Location", fields: ["venue"] },
  { id: "category", label: "Event Type", fields: ["category"] },
  { id: "date", label: "Date Range", fields: ["date_from", "date_to"] },
  { id: "price", label: "Price Range", fields: ["min_price", "max_price"] },
];

export default function EventSearchForm({
  isOpen = false,
  onClose,
  onSearch,
  onReset,
  loading = false,
}) {
  const [filters, setFilters] = useState(INITIAL_FILTERS);
  const [activeBases, setActiveBases] = useState([]);

  if (!isOpen) {
    return null;
  }

  const hasBasis = (basisId) => activeBases.includes(basisId);

  const toggleBasis = (basisId) => {
    const config = SEARCH_BASES.find((item) => item.id === basisId);
    if (activeBases.includes(basisId)) {
      setActiveBases((prev) => prev.filter((id) => id !== basisId));
      if (config) {
        setFilters((prev) => {
          const next = { ...prev };
          config.fields.forEach((field) => {
            next[field] = "";
          });
          return next;
        });
      }
      return;
    }
    setActiveBases((prev) => [...prev, basisId]);
  };

  const updateField = (field) => (event) => {
    setFilters((prev) => ({ ...prev, [field]: event.target.value }));
  };

  const handleSubmit = (event) => {
    event.preventDefault();
    onSearch(filters);
  };

  const handleReset = () => {
    setFilters(INITIAL_FILTERS);
    setActiveBases([]);
    onReset();
  };

  return (
    <section
      aria-label="Search events"
      className="rounded-2xl border border-indigo-200/80 bg-white p-5 shadow-md"
    >
      <div className="mb-4 flex flex-wrap items-center justify-between gap-2">
        <div className="flex items-center gap-2.5">
          <span
            aria-hidden="true"
            className="inline-flex h-8 w-8 items-center justify-center rounded-lg bg-indigo-50 text-indigo-600"
          >
            <svg
              className="h-4 w-4"
              viewBox="0 0 24 24"
              fill="none"
              stroke="currentColor"
              strokeWidth="2"
              strokeLinecap="round"
              strokeLinejoin="round"
            >
              <circle cx="11" cy="11" r="8" />
              <line x1="21" y1="21" x2="16.65" y2="16.65" />
            </svg>
          </span>
          <div>
            <h2 className="text-base font-semibold text-slate-900">
              Search Events
            </h2>
            <p className="text-xs text-slate-500">
              Choose the criteria you want to search by
            </p>
          </div>
        </div>
        {onClose && (
          <button
            type="button"
            onClick={onClose}
            aria-label="Close search"
            className="focus-ring rounded-lg p-1.5 text-slate-400 transition hover:bg-slate-100 hover:text-slate-700"
          >
            <svg
              className="h-4 w-4"
              viewBox="0 0 24 24"
              fill="none"
              stroke="currentColor"
              strokeWidth="2"
              strokeLinecap="round"
              strokeLinejoin="round"
              aria-hidden="true"
            >
              <line x1="18" y1="6" x2="6" y2="18" />
              <line x1="6" y1="6" x2="18" y2="18" />
            </svg>
          </button>
        )}
      </div>

      <div className="mb-4 flex flex-wrap items-center gap-2">
        <span className="text-xs font-semibold uppercase tracking-wide text-slate-500">
          Search by:
        </span>
        {SEARCH_BASES.map((basis) => {
          const active = hasBasis(basis.id);
          return (
            <button
              key={basis.id}
              type="button"
              aria-pressed={active}
              onClick={() => toggleBasis(basis.id)}
              className={`focus-ring rounded-full border px-3 py-1 text-xs font-semibold transition ${
                active
                  ? "border-indigo-600 bg-indigo-600 text-white shadow-sm"
                  : "border-slate-300 bg-slate-50 text-slate-700 hover:border-indigo-300 hover:bg-indigo-50/60"
              }`}
            >
              {basis.label}
            </button>
          );
        })}
      </div>

      <form onSubmit={handleSubmit} className="space-y-4">
        {activeBases.length === 0 ? (
          <p className="rounded-xl border border-dashed border-slate-200 bg-slate-50/70 px-4 py-3 text-xs text-slate-500">
            Select one or more options above (Name, Location, Event Type, Date
            Range, or Price Range) to enter filters.
          </p>
        ) : (
          <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
            {hasBasis("name") && (
              <div>
                <label
                  htmlFor="search-name"
                  className="mb-1 block text-xs font-medium text-slate-700"
                >
                  Search Name
                </label>
                <input
                  id="search-name"
                  type="text"
                  value={filters.name}
                  onChange={updateField("name")}
                  placeholder="Event name..."
                  className="focus-ring w-full rounded-xl border border-slate-300 bg-white px-3 py-2 text-sm text-slate-900 placeholder:text-slate-400 transition hover:border-slate-400"
                />
              </div>
            )}

            {hasBasis("venue") && (
              <div>
                <label
                  htmlFor="search-location"
                  className="mb-1 block text-xs font-medium text-slate-700"
                >
                  Location
                </label>
                <input
                  id="search-location"
                  type="text"
                  value={filters.venue}
                  onChange={updateField("venue")}
                  placeholder="Filter by venue..."
                  className="focus-ring w-full rounded-xl border border-slate-300 bg-white px-3 py-2 text-sm text-slate-900 placeholder:text-slate-400 transition hover:border-slate-400"
                />
              </div>
            )}

            {hasBasis("category") && (
              <div>
                <label
                  htmlFor="search-event-type"
                  className="mb-1 block text-xs font-medium text-slate-700"
                >
                  Event Type
                </label>
                <input
                  id="search-event-type"
                  type="text"
                  value={filters.category}
                  onChange={updateField("category")}
                  placeholder="Filter by category..."
                  className="focus-ring w-full rounded-xl border border-slate-300 bg-white px-3 py-2 text-sm text-slate-900 placeholder:text-slate-400 transition hover:border-slate-400"
                />
              </div>
            )}

            {hasBasis("date") && (
              <>
                <div>
                  <label
                    htmlFor="search-date-from"
                    className="mb-1 block text-xs font-medium text-slate-700"
                  >
                    Date From
                  </label>
                  <input
                    id="search-date-from"
                    type="date"
                    value={filters.date_from}
                    onChange={updateField("date_from")}
                    className="focus-ring w-full rounded-xl border border-slate-300 bg-white px-3 py-2 text-sm text-slate-900 transition hover:border-slate-400"
                  />
                </div>

                <div>
                  <label
                    htmlFor="search-date-to"
                    className="mb-1 block text-xs font-medium text-slate-700"
                  >
                    Date To
                  </label>
                  <input
                    id="search-date-to"
                    type="date"
                    value={filters.date_to}
                    onChange={updateField("date_to")}
                    className="focus-ring w-full rounded-xl border border-slate-300 bg-white px-3 py-2 text-sm text-slate-900 transition hover:border-slate-400"
                  />
                </div>
              </>
            )}

            {hasBasis("price") && (
              <>
                <div>
                  <label
                    htmlFor="search-min-price"
                    className="mb-1 block text-xs font-medium text-slate-700"
                  >
                    Min Price
                  </label>
                  <input
                    id="search-min-price"
                    type="number"
                    min="0"
                    step="0.01"
                    value={filters.min_price}
                    onChange={updateField("min_price")}
                    placeholder="0.00"
                    className="focus-ring w-full rounded-xl border border-slate-300 bg-white px-3 py-2 text-sm text-slate-900 placeholder:text-slate-400 transition hover:border-slate-400"
                  />
                </div>

                <div>
                  <label
                    htmlFor="search-max-price"
                    className="mb-1 block text-xs font-medium text-slate-700"
                  >
                    Max Price
                  </label>
                  <input
                    id="search-max-price"
                    type="number"
                    min="0"
                    step="0.01"
                    value={filters.max_price}
                    onChange={updateField("max_price")}
                    placeholder="500.00"
                    className="focus-ring w-full rounded-xl border border-slate-300 bg-white px-3 py-2 text-sm text-slate-900 placeholder:text-slate-400 transition hover:border-slate-400"
                  />
                </div>
              </>
            )}
          </div>
        )}

        <div className="flex flex-wrap items-center justify-end gap-2 border-t border-slate-100 pt-3">
          <button
            type="button"
            disabled={loading}
            onClick={handleReset}
            className="focus-ring rounded-xl border border-slate-300 bg-white px-4 py-2 text-sm font-medium text-slate-700 transition hover:bg-slate-100 disabled:cursor-not-allowed disabled:opacity-60"
          >
            Reset
          </button>
          <button
            type="submit"
            disabled={loading}
            className="focus-ring rounded-xl bg-indigo-600 px-5 py-2 text-sm font-semibold text-white shadow-sm transition hover:bg-indigo-700 disabled:cursor-not-allowed disabled:opacity-60"
          >
            Search
          </button>
        </div>
      </form>
    </section>
  );
}
