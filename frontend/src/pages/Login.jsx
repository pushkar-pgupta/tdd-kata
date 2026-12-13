import { useState } from "react";
import { useAuth } from "../AuthContext";
import { Alert, btn, field } from "../ui";

export default function Login() {
  const { login, register } = useAuth();
  const [mode, setMode] = useState("login");
  const [form, setForm] = useState({ name: "", email: "", password: "" });
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  const set = (key) => (e) => setForm({ ...form, [key]: e.target.value });

  async function submit(e) {
    e.preventDefault();
    setError("");
    setBusy(true);
    try {
      if (mode === "login") await login(form.email, form.password);
      else await register(form.name, form.email, form.password);
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  }

  return (
    <form onSubmit={submit} className="mx-auto mt-10 max-w-sm rounded border bg-white p-6 shadow-sm">
      <h1 className="mb-4 text-xl font-semibold">
        {mode === "login" ? "Log in" : "Create an account"}
      </h1>
      <Alert>{error}</Alert>

      {mode === "register" && (
        <label className="mb-3 block text-sm">
          Name
          <input className={field} value={form.name} onChange={set("name")} required />
        </label>
      )}
      <label className="mb-3 block text-sm">
        Email
        <input className={field} type="email" value={form.email} onChange={set("email")} required />
      </label>
      <label className="mb-4 block text-sm">
        Password {mode === "register" && <span className="text-gray-400">(8-72 characters)</span>}
        <input
          className={field}
          type="password"
          value={form.password}
          onChange={set("password")}
          required
        />
      </label>

      <button className={`${btn} w-full`} disabled={busy}>
        {mode === "login" ? "Log in" : "Register"}
      </button>
      <button
        type="button"
        className="mt-3 w-full text-sm text-indigo-600 hover:underline"
        onClick={() => {
          setError("");
          setMode(mode === "login" ? "register" : "login");
        }}
      >
        {mode === "login" ? "New here? Create an account" : "Already registered? Log in"}
      </button>
    </form>
  );
}