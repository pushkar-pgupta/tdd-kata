import { useCallback, useEffect, useState } from "react";
import { api } from "../api";
import {
  Alert, btn, btnDanger, btnGhost, CATEGORIES, field, money, toLocalInput, when,
} from "../ui";

const BLANK = {
  code: "", name: "", venue: "", category: "concert", starts_at: "", price: "", seats_available: "",
};

export default function Admin() {
  const [events, setEvents] = useState([]);
  const [form, setForm] = useState(BLANK);
  const [editingId, setEditingId] = useState(null);
  const [seatInputs, setSeatInputs] = useState({});
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");

  const load = useCallback(async () => {
    try {
      setEvents(await api("/api/events"));
    } catch (e) {
      setError(e.message);
    }
  }, []);

  useEffect(() => {
    load();
  }, [load]);

  const set = (key) => (e) => setForm({ ...form, [key]: e.target.value });

  function startEdit(event) {
    setEditingId(event.id);
    setForm({ ...event, starts_at: toLocalInput(event.starts_at) });
    setError("");
    setNotice("");
  }

  function resetForm() {
    setEditingId(null);
    setForm(BLANK);
  }

  async function save(e) {
    e.preventDefault();
    setError("");
    setNotice("");
    const body = {
      code: form.code,
      name: form.name,
      venue: form.venue,
      category: form.category,
      starts_at: new Date(form.starts_at).toISOString(),
      price: Number(form.price),
    };
    try {
      if (editingId) {
        await api(`/api/events/${editingId}`, { method: "PUT", body });
        setNotice("Event updated.");
      } else {
        await api("/api/events", {
          method: "POST",
          body: { ...body, seats_available: Number(form.seats_available) },
        });
        setNotice("Event created.");
      }
      resetForm();
      load();
    } catch (err) {
      setError(err.message);
    }
  }

  async function remove(event) {
    if (!window.confirm(`Delete "${event.name}"?`)) return;
    setError("");
    setNotice("");
    try {
      await api(`/api/events/${event.id}`, { method: "DELETE" });
      setNotice("Event deleted.");
      load();
    } catch (err) {
      setError(err.message); // e.g. "Cannot delete an event that has bookings"
    }
  }

  async function addSeats(event) {
    setError("");
    setNotice("");
    try {
      await api(`/api/events/${event.id}/add-seats`, {
        method: "POST",
        body: { seats: Number(seatInputs[event.id]) },
      });
      setSeatInputs({ ...seatInputs, [event.id]: "" });
      setNotice(`Seats added to ${event.name}.`);
      load();
    } catch (err) {
      setError(err.message);
    }
  }

  return (
    <div>
      <h1 className="mb-3 text-xl font-semibold">Manage events</h1>
      <Alert>{error}</Alert>
      <Alert kind="success">{notice}</Alert>

      <form onSubmit={save} className="mb-6 grid gap-2 rounded border bg-white p-3 sm:grid-cols-3">
        <h2 className="font-medium sm:col-span-3">{editingId ? "Edit event" : "Add event"}</h2>
        <input className={field} placeholder="Code (unique)" value={form.code} onChange={set("code")} required />
        <input className={field} placeholder="Name" value={form.name} onChange={set("name")} required />
        <input className={field} placeholder="Venue" value={form.venue} onChange={set("venue")} required />
        <select className={field} value={form.category} onChange={set("category")}>
          {CATEGORIES.map((c) => <option key={c} value={c}>{c}</option>)}
        </select>
        <input className={field} type="datetime-local" value={form.starts_at} onChange={set("starts_at")} required />
        <input className={field} type="number" min="0" step="0.01" placeholder="Ticket price"
               value={form.price} onChange={set("price")} required />
        {!editingId && (
          <input className={field} type="number" min="0" step="1" placeholder="Seats available"
                 value={form.seats_available} onChange={set("seats_available")} required />
        )}
        <div className="flex gap-2 sm:col-span-3">
          <button className={btn}>{editingId ? "Save changes" : "Create event"}</button>
          {editingId && <button type="button" className={btnGhost} onClick={resetForm}>Cancel edit</button>}
        </div>
      </form>

      <ul className="space-y-3">
        {events.map((event) => (
          <li key={event.id} className="rounded border bg-white p-4 shadow-sm">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <div>
                <h3 className="font-semibold">{event.name} <span className="text-sm text-gray-400">{event.code}</span></h3>
                <p className="text-sm text-gray-600">
                  {event.venue} · {event.category} · {when(event.starts_at)} · {money(event.price)} · {event.seats_available} seats
                </p>
              </div>
              <div className="flex gap-2">
                <button className={btnGhost} onClick={() => startEdit(event)}>Edit</button>
                <button className={btnDanger} onClick={() => remove(event)}>Delete</button>
              </div>
            </div>
            <div className="mt-3 flex items-center gap-2">
              <input className={`${field} max-w-32`} type="number" min="1" step="1" placeholder="Seats to add"
                     value={seatInputs[event.id] || ""}
                     onChange={(e) => setSeatInputs({ ...seatInputs, [event.id]: e.target.value })} />
              <button className={btn} disabled={!seatInputs[event.id]} onClick={() => addSeats(event)}>
                Add seats
              </button>
            </div>
          </li>
        ))}
      </ul>
    </div>
  );
}