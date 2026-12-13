import { useCallback, useEffect, useState } from "react";
import { api } from "../api";
import { Alert, btnDanger, hasStarted, money, when } from "../ui";

export default function MyBookings() {
  const [bookings, setBookings] = useState([]);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");

  const load = useCallback(async () => {
    try {
      setBookings(await api("/api/bookings/me"));
    } catch (e) {
      setError(e.message);
    }
  }, []);

  useEffect(() => {
    load();
  }, [load]);

  async function cancel(booking) {
    setError("");
    setNotice("");
    try {
      await api(`/api/bookings/${booking.id}/cancel`, { method: "POST" });
      setNotice(`Cancelled your booking for ${booking.event.name}.`);
      load();
    } catch (e) {
      setError(e.message);
    }
  }

  return (
    <div>
      <h1 className="mb-3 text-xl font-semibold">My bookings</h1>
      <Alert>{error}</Alert>
      <Alert kind="success">{notice}</Alert>
      {bookings.length === 0 && !error && <p className="text-gray-500">You have no bookings yet.</p>}

      <ul className="space-y-3">
        {bookings.map((b) => {
          // Cancel is offered only for confirmed bookings of events that have not started.
          const canCancel = b.status === "confirmed" && !hasStarted(b.event.starts_at);
          return (
            <li key={b.id} className="flex flex-wrap items-center justify-between gap-3 rounded border bg-white p-4 shadow-sm">
              <div>
                <h3 className="font-semibold">{b.event.name}</h3>
                <p className="text-sm text-gray-600">{b.event.venue} · {when(b.event.starts_at)}</p>
                <p className="text-sm">
                  {b.tickets} ticket(s) · {money(b.total_price)} · booked {when(b.booked_at)}
                </p>
                <span className={`text-xs font-medium ${b.status === "confirmed" ? "text-green-700" : "text-gray-500"}`}>
                  {b.status.toUpperCase()}
                </span>
              </div>
              {canCancel && <button className={btnDanger} onClick={() => cancel(b)}>Cancel</button>}
            </li>
          );
        })}
      </ul>
    </div>
  );
}