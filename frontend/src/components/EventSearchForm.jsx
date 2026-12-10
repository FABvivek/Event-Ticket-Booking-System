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

export default function EventSearchForm({
  onSearch,
  onReset,
  loading = false,
}) {
  const [filters, setFilters] = useState(INITIAL_FILTERS);

  const updateField = (field) => (event) => {
    setFilters((prev) => ({ ...prev, [field]: event.target.value }));
  };

  const handleSubmit = (event) => {
    event.preventDefault();
    onSearch(filters);
  };

  const handleReset = () => {
    setFilters(INITIAL_FILTERS);
    onReset();
  };

  return (
    <section
      aria-label="Search events"
      className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm"
    >
      <div className="mb-4 flex items-center justify-between gap-2">
        <div className="flex items-center gap-2">
          <span
            aria-hidden="true"
            className="inline-flex h-7 w-7 items-center justify-center rounded-lg bg-indigo-50 text-indigo-600"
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
          <h2 className="text-base font-semibold text-slate-900">
            Search Events
          </h2>
        </div>
      </div>

      <form
        onSubmit={handleSubmit}
        className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4"
      >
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

        <div className="flex items-end gap-2">
          <button
            type="submit"
            disabled={loading}
            className="focus-ring flex-1 rounded-xl bg-indigo-600 px-3.5 py-2 text-sm font-semibold text-white shadow-sm transition hover:bg-indigo-700 disabled:cursor-not-allowed disabled:opacity-60"
          >
            Search
          </button>
          <button
            type="button"
            disabled={loading}
            onClick={handleReset}
            className="focus-ring rounded-xl border border-slate-300 bg-white px-3.5 py-2 text-sm font-medium text-slate-700 transition hover:bg-slate-100 disabled:cursor-not-allowed disabled:opacity-60"
          >
            Reset
          </button>
        </div>
      </form>
    </section>
  );
}
