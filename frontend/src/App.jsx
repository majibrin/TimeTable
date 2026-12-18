import {
  BrowserRouter,
  Routes,
  Route,
  Navigate,
} from 'react-router-dom';

import { AuthProvider, useAuth } from './context/AuthContext';

import ProtectedRoute from './components/ProtectedRoute';
import Login from './pages/Login';
import Signup from './pages/Signup';
import OfficerDashboard from './pages/OfficerDashboard';
import SuperAdminDashboard from './pages/SuperAdminDashboard';
import DepartmentDashboard from './pages/DepartmentDashboard';
import StudentDashboard from './pages/StudentDashboard';

const ROLE_ROUTES = {
  SUPER_ADMIN: '/superadmin',
  TIMETABLE_OFFICER: '/officer',
  DEPARTMENT: '/department',
  STUDENT: '/student',
};

function RoleRouter() {
  const { user, logout } = useAuth();

  const destination = ROLE_ROUTES[user?.role];

  if (!destination) {
    return (
      <div className="min-h-screen flex flex-col items-center justify-center gap-4">
        <p className="text-sm text-slate-600">
          Your account has an unsupported role.
        </p>

        <button
          onClick={logout}
          className="rounded bg-blue-600 px-4 py-2 text-sm text-white"
        >
          SIGN OUT
        </button>
      </div>
    );
  }

  return <Navigate to={destination} replace />;
}

function AppRoutes() {
  return (
    <Routes>
      <Route
        path="/login"
        element={
          <ProtectedRoute guestOnly>
            <Login />
          </ProtectedRoute>
        }
      />

      <Route
        path="/signup"
        element={
          <ProtectedRoute guestOnly>
            <Signup />
          </ProtectedRoute>
        }
      />

      <Route
        path="/"
        element={
          <ProtectedRoute>
            <RoleRouter />
          </ProtectedRoute>
        }
      />

      <Route
        path="/superadmin"
        element={
          <ProtectedRoute allowedRoles={['SUPER_ADMIN']}>
            <SuperAdminDashboard />
          </ProtectedRoute>
        }
      />

      <Route
        path="/officer"
        element={
          <ProtectedRoute allowedRoles={[
            'TIMETABLE_OFFICER',
            'SUPER_ADMIN',
          ]}>
            <OfficerDashboard />
          </ProtectedRoute>
        }
      />

      <Route
        path="/department"
        element={
          <ProtectedRoute allowedRoles={['DEPARTMENT']}>
            <DepartmentDashboard />
          </ProtectedRoute>
        }
      />

      <Route
        path="/student"
        element={
          <ProtectedRoute allowedRoles={['STUDENT']}>
            <StudentDashboard />
          </ProtectedRoute>
        }
      />

      <Route
        path="*"
        element={
          <ProtectedRoute>
            <RoleRouter />
          </ProtectedRoute>
        }
      />
    </Routes>
  );
}

export default function App() {
  return (
    <AuthProvider>
      <BrowserRouter>
        <AppRoutes />
      </BrowserRouter>
    </AuthProvider>
  );
}
