import { useCallback, useEffect, useState } from "react";
import { api } from "../api";
import { Alert, btn, btnGhost, CATEGORIES, field, hasStarted, money, when } from "../ui";

const EMPTY = {
  name: "", venue: "", category: "", date_from: "", date_to: "", min_price: "", max_price: "",
};

// Why a Book button must be disabled, or null when booking is possible.
function blockedReason(event) {
  if (hasStarted(event.starts_at)) return "Started";
  if (event.seats_available === 0) return "Sold out";
  return null;
}

export default function Events() {
  const [filters, setFilters] = useState(EMPTY);
  const [events, setEvents] = useState([]);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const [target, setTarget] = useState(null); // event being booked
  const [tickets, setTickets] = useState(1);
  const [dialogError, setDialogError] = useState("");
  const [busy, setBusy] = useState(false);

  const load = useCallback(async (f) => {
    try {
      setError("");
      setEvents(await api("/api/events/search", { params: f }));
    } catch (e) {
      setError(e.message);
    }
  }, []);

  useEffect(() => {
    load(EMPTY);
  }, [load]);

  const set = (key) => (e) => setFilters({ ...filters, [key]: e.target.value });

  function openDialog(event) {
    setTarget(event);
    setTickets(1);
    setDialogError("");
  }

  async function confirmBooking() {
    setBusy(true);
    setDialogError("");
    try {
      const booking = await api(`/api/events/${target.id}/book`, {
        method: "POST",
        body: { tickets: Number(tickets) },
      });
      setNotice(
        `Booked ${booking.tickets} ticket(s) for ${booking.event.name}. Total ${money(booking.total_price)}.`
      );
      setTarget(null);
      load(filters);
    } catch (e) {
      setDialogError(e.message);
    } finally {
      setBusy(false);
    }
  }

  return (
    <div>
      <h1 className="mb-3 text-xl font-semibold">Upcoming events</h1>

      <form
        onSubmit={(e) => { e.preventDefault(); load(filters); }}
        className="mb-4 grid gap-2 rounded border bg-white p-3 sm:grid-cols-4"
      >
        <input className={field} placeholder="Name" value={filters.name} onChange={set("name")} />
        <input className={field} placeholder="Venue" value={filters.venue} onChange={set("venue")} />
        <select className={field} value={filters.category} onChange={set("category")}>
          <option value="">All categories</option>
          {CATEGORIES.map((c) => <option key={c} value={c}>{c}</option>)}
        </select>
        <div className="flex gap-2">
          <input className={field} type="number" min="0" placeholder="Min price"
                 value={filters.min_price} onChange={set("min_price")} />
          <input className={field} type="number" min="0" placeholder="Max price"
                 value={filters.max_price} onChange={set("max_price")} />
        </div>
        <label className="text-xs text-gray-500">From
          <input className={field} type="date" value={filters.date_from} onChange={set("date_from")} />
        </label>
        <label className="text-xs text-gray-500">To
          <input className={field} type="date" value={filters.date_to} onChange={set("date_to")} />
        </label>
        <div className="flex items-end gap-2 sm:col-span-2">
          <button className={btn}>Search</button>
          <button type="button" className={btnGhost}
                  onClick={() => { setFilters(EMPTY); load(EMPTY); }}>
            Clear
          </button>
        </div>
      </form>

      <Alert>{error}</Alert>
      <Alert kind="success">{notice}</Alert>

      {events.length === 0 && !error && <p className="text-gray-500">No upcoming events found.</p>}

      <ul className="grid gap-3 sm:grid-cols-2">
        {events.map((event) => {
          const blocked = blockedReason(event);
          return (
            <li key={event.id} className="rounded border bg-white p-4 shadow-sm">
              <div className="flex items-start justify-between gap-2">
                <h3 className="font-semibold">{event.name}</h3>
                <span className="rounded bg-indigo-50 px-2 py-0.5 text-xs text-indigo-700">
                  {event.category}
                </span>
              </div>
              <p className="text-sm text-gray-600">{event.venue}</p>
              <p className="text-sm text-gray-600">{when(event.starts_at)}</p>
              <p className="mt-2 text-sm">
                {money(event.price)} · {event.seats_available} seats left ·{" "}
                <span className="text-gray-400">{event.code}</span>
              </p>
              <button className={`${btn} mt-3`} disabled={!!blocked} onClick={() => openDialog(event)}>
                {blocked || "Book"}
              </button>
            </li>
          );
        })}
      </ul>

      {target && (
        <div className="fixed inset-0 flex items-center justify-center bg-black/40 p-4">
          <div className="w-full max-w-sm rounded bg-white p-5 shadow-lg">
            <h2 className="mb-1 font-semibold">Book {target.name}</h2>
            <p className="mb-3 text-sm text-gray-600">
              {money(target.price)} per ticket · {target.seats_available} left
            </p>
            <Alert>{dialogError}</Alert>
            <label className="mb-1 block text-sm">Number of tickets</label>
            <input className={field} type="number" min="1" max={target.seats_available} step="1"
                   value={tickets} onChange={(e) => setTickets(e.target.value)} />
            <p className="mt-2 text-sm">Total: {money(target.price * (Number(tickets) || 0))}</p>
            <div className="mt-4 flex justify-end gap-2">
              <button className={btnGhost} onClick={() => setTarget(null)}>Close</button>
              <button className={btn} disabled={busy} onClick={confirmBooking}>Confirm</button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}