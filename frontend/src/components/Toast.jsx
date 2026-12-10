export default function Toast({ message, variant = "success", onDismiss }) {
  if (!message) {
    return null;
  }

  const isError = variant === "error";

  return (
    <div
      role={isError ? "alert" : "status"}
      className={`flex items-start justify-between gap-3 rounded-xl border px-4 py-3 text-sm shadow-sm transition ${
        isError
          ? "border-rose-200 bg-rose-50 text-rose-900"
          : "border-emerald-200 bg-emerald-50 text-emerald-900"
      }`}
    >
      <div className="flex items-center gap-2.5">
        <span
          aria-hidden="true"
          className={`inline-flex h-5 w-5 shrink-0 items-center justify-center rounded-full text-xs font-bold ${
            isError
              ? "bg-rose-200 text-rose-800"
              : "bg-emerald-200 text-emerald-800"
          }`}
        >
          {isError ? "!" : "✓"}
        </span>
        <p className="font-medium">{message}</p>
      </div>
      {onDismiss && (
        <button
          type="button"
          onClick={onDismiss}
          aria-label="Dismiss notification"
          className="focus-ring rounded-md px-1.5 py-0.5 text-xs font-semibold opacity-70 hover:opacity-100"
        >
          ✕
        </button>
      )}
    </div>
  );
}
