import JadwalLoader from './JadwalLoader';
import { Navigate } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';

export default function ProtectedRoute({
  children,
  allowedRoles,
  guestOnly = false,
}) {
  const {
    user,
    loading,
    sessionError,
    restore,
    logout,
  } = useAuth();

  if (loading) {
    return (
      <JadwalLoader
        fullscreen
        message="Connecting to Jadwal..."
      />
    );
  }

  if (sessionError) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-slate-50 p-4">
        <div className="max-w-md rounded-lg border bg-white p-6 text-center">
          <h2 className="font-bold text-slate-800">
            CONNECTION UNAVAILABLE
          </h2>

          <p className="my-4 text-sm text-slate-600">
            {sessionError}
          </p>

          <button
            onClick={restore}
            className="rounded bg-indigo-600 px-5 py-2 text-sm font-bold text-white"
          >
            RETRY CONNECTION
          </button>

          <button
            onClick={logout}
            className="mt-3 block w-full text-sm text-slate-500"
          >
            SIGN OUT
          </button>
        </div>
      </div>
    );
  }

  if (guestOnly) {
    return user
      ? <Navigate to="/" replace />
      : children;
  }

  if (!user) return <Navigate to="/login" replace />;

  if (allowedRoles && !allowedRoles.includes(user.role)) {
    return <Navigate to="/" replace />;
  }

  return children;
}
