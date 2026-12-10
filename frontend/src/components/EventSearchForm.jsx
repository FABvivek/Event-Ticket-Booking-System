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
    <section className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
      <h2 className="mb-4 text-lg font-semibold text-slate-900">
        Search Events
      </h2>

      <form onSubmit={handleSubmit} className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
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
            className="w-full rounded-lg border border-slate-300 px-3 py-1.5 text-sm focus:border-indigo-500 focus:outline-none focus:ring-2 focus:ring-indigo-200"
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
            className="w-full rounded-lg border border-slate-300 px-3 py-1.5 text-sm focus:border-indigo-500 focus:outline-none focus:ring-2 focus:ring-indigo-200"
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
            className="w-full rounded-lg border border-slate-300 px-3 py-1.5 text-sm focus:border-indigo-500 focus:outline-none focus:ring-2 focus:ring-indigo-200"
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
            className="w-full rounded-lg border border-slate-300 px-3 py-1.5 text-sm focus:border-indigo-500 focus:outline-none focus:ring-2 focus:ring-indigo-200"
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
            className="w-full rounded-lg border border-slate-300 px-3 py-1.5 text-sm focus:border-indigo-500 focus:outline-none focus:ring-2 focus:ring-indigo-200"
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
            className="w-full rounded-lg border border-slate-300 px-3 py-1.5 text-sm focus:border-indigo-500 focus:outline-none focus:ring-2 focus:ring-indigo-200"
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
            className="w-full rounded-lg border border-slate-300 px-3 py-1.5 text-sm focus:border-indigo-500 focus:outline-none focus:ring-2 focus:ring-indigo-200"
          />
        </div>

        <div className="flex items-end gap-2">
          <button
            type="submit"
            disabled={loading}
            className="flex-1 rounded-lg bg-indigo-600 px-3 py-1.5 text-sm font-semibold text-white transition hover:bg-indigo-700 disabled:opacity-60"
          >
            Search
          </button>
          <button
            type="button"
            disabled={loading}
            onClick={handleReset}
            className="rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-sm font-medium text-slate-700 transition hover:bg-slate-100 disabled:opacity-60"
          >
            Reset
          </button>
        </div>
      </form>
    </section>
  );
}
