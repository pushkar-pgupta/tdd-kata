import { Link, Navigate, Route, Routes } from "react-router-dom";
import { useAuth } from "./AuthContext";
import Admin from "./pages/Admin";
import Events from "./pages/Events";
import Login from "./pages/Login";
import MyBookings from "./pages/MyBookings";

// Sends visitors to /login when they are not signed in (or not admin, where required).
function Protected({ children, adminOnly = false }) {
  const { user, loading } = useAuth();
  if (loading) return <p className="p-6">Loading...</p>;
  if (!user) return <Navigate to="/login" replace />;
  if (adminOnly && user.role !== "admin") return <Navigate to="/" replace />;
  return children;
}

export default function App() {
  const { user, logout } = useAuth();

  return (
    <div className="min-h-screen bg-gray-50 text-gray-900">
      <nav className="flex flex-wrap items-center gap-4 border-b bg-white px-4 py-3">
        <span className="font-bold text-indigo-600">Event Tickets</span>
        {user && (
          <>
            <Link to="/" className="text-sm hover:underline">Events</Link>
            <Link to="/bookings" className="text-sm hover:underline">My Bookings</Link>
            {user.role === "admin" && (
              <Link to="/admin" className="text-sm hover:underline">Admin</Link>
            )}
            <span className="ml-auto text-sm text-gray-500">
              {user.name} ({user.role})
            </span>
            <button onClick={logout} className="text-sm text-indigo-600 hover:underline">
              Log out
            </button>
          </>
        )}
      </nav>

      <main className="mx-auto max-w-5xl p-4">
        <Routes>
          <Route path="/login" element={user ? <Navigate to="/" replace /> : <Login />} />
          <Route path="/" element={<Protected><Events /></Protected>} />
          <Route path="/bookings" element={<Protected><MyBookings /></Protected>} />
          <Route path="/admin" element={<Protected adminOnly><Admin /></Protected>} />
          <Route path="*" element={<Navigate to="/" replace />} />
        </Routes>
      </main>
    </div>
  );
}