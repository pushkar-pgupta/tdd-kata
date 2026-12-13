// Shared styles and small helpers so every page looks consistent.
export const CATEGORIES = ["concert", "conference", "sports", "theatre"];

export const btn =
  "rounded bg-indigo-600 px-3 py-1.5 text-sm font-medium text-white hover:bg-indigo-700 disabled:cursor-not-allowed disabled:bg-gray-300";
export const btnGhost = "rounded border border-gray-300 px-3 py-1.5 text-sm hover:bg-gray-100";
export const btnDanger =
  "rounded bg-red-600 px-3 py-1.5 text-sm font-medium text-white hover:bg-red-700";
export const field = "w-full rounded border border-gray-300 px-2 py-1.5 text-sm";

export const money = (n) =>
  new Intl.NumberFormat("en-IN", { style: "currency", currency: "INR" }).format(n);
export const when = (iso) =>
  new Date(iso).toLocaleString([], { dateStyle: "medium", timeStyle: "short" });
export const hasStarted = (iso) => new Date(iso) <= new Date();

// <input type="datetime-local"> wants local time as YYYY-MM-DDTHH:mm.
export function toLocalInput(iso) {
  const d = new Date(iso);
  const pad = (n) => String(n).padStart(2, "0");
  return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}T${pad(d.getHours())}:${pad(d.getMinutes())}`;
}

export function Alert({ kind = "error", children }) {
  if (!children) return null;
  const color =
    kind === "error"
      ? "border-red-200 bg-red-50 text-red-700"
      : "border-green-200 bg-green-50 text-green-700";
  return <p className={`mb-3 rounded border px-3 py-2 text-sm ${color}`}>{children}</p>;
}