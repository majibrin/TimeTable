import { useState, useEffect, useCallback } from 'react';
import API from '../api/client';
import { useAuth } from '../context/AuthContext';
import { getErrorMessage } from '../context/AuthActions';

const ROLES = [
  'SUPER_ADMIN',
  'TIMETABLE_OFFICER',
  'DEPARTMENT',
  'STUDENT',
];

const INITIAL_FORM = {
  username: '',
  email: '',
  phone: '',
  first_name: '',
  last_name: '',
  password: '',
  role: 'STUDENT',
  department: '',
};

const ROLE_COLORS = {
  SUPER_ADMIN: 'bg-purple-50 text-purple-700',
  TIMETABLE_OFFICER: 'bg-blue-50 text-blue-700',
  DEPARTMENT: 'bg-amber-50 text-amber-700',
  STUDENT: 'bg-green-50 text-green-700',
};

const inputClass = 'w-full rounded border border-slate-300 bg-slate-50 px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-blue-600/20 focus:border-blue-600';

const labelClass = 'block text-xs font-bold text-slate-600 uppercase tracking-wider mb-1';

const roleLabel = role => role.replaceAll('_', ' ');

const requiresDepartment = role =>
  ['STUDENT', 'DEPARTMENT'].includes(role);

function AccountFields({
  form,
  setForm,
  departments,
  editing = false,
  ownAccount = false,
}) {
  const [showPassword, setShowPassword] = useState(false);

  const update = (field, value) => {
    setForm(previous => ({
      ...previous,
      [field]: value,
    }));
  };

  const fields = [
    ['username', 'Username', 'text', true],
    ['first_name', 'First Name', 'text', true],
    ['last_name', 'Last Name', 'text', true],
    ['email', 'Email (optional)', 'email', false],
    ['phone', 'Phone (optional)', 'tel', false],
  ];

  return (
    <div className="space-y-3">
      {fields.map(([field, label, type, required]) => (
        <div key={field}>
          <label
            htmlFor={`${editing ? 'edit' : 'create'}-${field}`}
            className={labelClass}
          >
            {label}
          </label>

          <input
            id={`${editing ? 'edit' : 'create'}-${field}`}
            type={type}
            value={form[field] ?? ''}
            onChange={e => update(field, e.target.value)}
            required={required}
            className={inputClass}
          />
        </div>
      ))}

      {editing && form.phone && (
        <p className="text-xs text-slate-500">
          {form.is_phone_verified
            ? 'Previously verified phone. Changing it resets verification.'
            : 'Phone is not verified.'}
        </p>
      )}

      {!editing && (
        <div>
          <label htmlFor="create-password" className={labelClass}>
            Password
          </label>

          <div className="relative">
            <input
              id="create-password"
              type={showPassword ? 'text' : 'password'}
              autoComplete="new-password"
              value={form.password}
              onChange={e => update('password', e.target.value)}
              required
              minLength={8}
              className={`${inputClass} pr-16`}
            />

            <button
              type="button"
              onClick={() => setShowPassword(value => !value)}
              className="absolute right-3 top-1/2 -translate-y-1/2 text-xs font-bold text-slate-500"
            >
              {showPassword ? 'HIDE' : 'SHOW'}
            </button>
          </div>

          <p className="mt-1 text-xs text-slate-500">
            At least 8 characters. Avoid common or entirely
            numeric passwords.
          </p>
        </div>
      )}

      <div>
        <label
          htmlFor={`${editing ? 'edit' : 'create'}-role`}
          className={labelClass}
        >
          Role
        </label>

        <select
          id={`${editing ? 'edit' : 'create'}-role`}
          value={form.role}
          disabled={ownAccount}
          onChange={e => setForm(previous => ({
            ...previous,
            role: e.target.value,
            department: '',
          }))}
          className={inputClass}
        >
          {ROLES.map(role => (
            <option key={role} value={role}>
              {roleLabel(role)}
            </option>
          ))}
        </select>
      </div>

      {requiresDepartment(form.role) && (
        <div>
          <label
            htmlFor={`${editing ? 'edit' : 'create'}-department`}
            className={labelClass}
          >
            Department (required)
          </label>

          <select
            id={`${editing ? 'edit' : 'create'}-department`}
            value={form.department || ''}
            onChange={e => update('department', e.target.value)}
            required
            className={inputClass}
          >
            <option value="">Select department</option>

            {departments.map(department => (
              <option
                key={department.id}
                value={department.id}
              >
                {department.name}
              </option>
            ))}
          </select>

          {!departments.length && (
            <p className="mt-2 text-xs text-amber-700">
              A timetable officer must create a department
              before this account can be registered.
            </p>
          )}
        </div>
      )}
    </div>
  );
}

function accountPayload(form) {
  return {
    username: form.username.trim(),
    first_name: form.first_name.trim(),
    last_name: form.last_name.trim(),
    email: form.email?.trim() || null,
    phone: form.phone?.trim() || null,
    role: form.role,
    department: requiresDepartment(form.role)
      ? Number(form.department) || null
      : null,
  };
}

export default function SuperAdminDashboard() {
  const { user, setUser, logout } = useAuth();

  const [users, setUsers] = useState([]);
  const [departments, setDepartments] = useState([]);
  const [loading, setLoading] = useState(true);
  const [form, setForm] = useState(INITIAL_FORM);
  const [error, setError] = useState('');
  const [success, setSuccess] = useState('');
  const [filterRole, setFilterRole] = useState('');
  const [search, setSearch] = useState('');
  const [editingUser, setEditingUser] = useState(null);
  const [editError, setEditError] = useState('');
  const [busy, setBusy] = useState(false);

  const fetchAll = useCallback(async () => {
    setLoading(true);

    try {
      const [usersRes, deptsRes] = await Promise.all([
        API.get('users/'),
        API.get('departments/'),
      ]);

      setUsers(usersRes.data);
      setDepartments(deptsRes.data);
    } catch (err) {
      setError(getErrorMessage(err, 'Failed to load data.'));
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    fetchAll();
  }, [fetchAll]);

  const clearMessages = () => {
    setError('');
    setSuccess('');
  };

  const handleCreate = async event => {
    event.preventDefault();

    if (busy) return;

    clearMessages();

    if (requiresDepartment(form.role) && !form.department) {
      setError('Department is required for this role.');
      return;
    }

    setBusy(true);

    try {
      await API.post('users/', {
        ...accountPayload(form),
        password: form.password,
      });

      setSuccess('User created successfully.');
      setForm({ ...INITIAL_FORM });

      await fetchAll();
    } catch (err) {
      setError(getErrorMessage(err, 'Failed to create user.'));
    } finally {
      setBusy(false);
    }
  };

  const handleToggleActive = async account => {
    if (busy || account.id === user?.id) return;

    const action = account.is_active
      ? 'Deactivate'
      : 'Activate';

    if (!window.confirm(`${action} ${account.username}?`)) {
      return;
    }

    clearMessages();
    setBusy(true);

    try {
      await API.patch(`users/${account.id}/`, {
        is_active: !account.is_active,
      });

      setSuccess(`Account ${account.is_active
        ? 'deactivated'
        : 'activated'} successfully.`);

      await fetchAll();
    } catch (err) {
      setError(getErrorMessage(err, 'Failed to update user.'));
    } finally {
      setBusy(false);
    }
  };

  const handleEdit = async event => {
    event.preventDefault();

    if (busy) return;

    setEditError('');

    if (
      requiresDepartment(editingUser.role) &&
      !editingUser.department
    ) {
      setEditError('Department is required for this role.');
      return;
    }

    setBusy(true);

    try {
      const { data } = await API.patch(
        `users/${editingUser.id}/`,
        accountPayload(editingUser)
      );

      if (editingUser.id === user?.id) {
        setUser(previous => ({
          ...previous,
          ...data,
        }));
      }

      clearMessages();
      setSuccess('User updated successfully.');
      setEditingUser(null);

      await fetchAll();
    } catch (err) {
      setEditError(
        getErrorMessage(err, 'Failed to update user.')
      );
    } finally {
      setBusy(false);
    }
  };

  const query = search.trim().toLowerCase();

  const filteredUsers = users.filter(account => {
    const matchesRole =
      !filterRole || account.role === filterRole;

    const matchesSearch = [
      account.username,
      account.first_name,
      account.last_name,
      account.email,
      account.phone,
      account.department_name,
    ].filter(Boolean).join(' ').toLowerCase().includes(query);

    return matchesRole && matchesSearch;
  });

  return (
    <div className="min-h-screen bg-slate-50">
      <header className="bg-white border-b border-slate-200 px-4 py-3">
        <div className="max-w-7xl mx-auto flex flex-wrap items-center justify-between gap-3">
          <div>
            <h1 className="text-sm font-bold text-slate-900">
              SUPER ADMIN
            </h1>

            <p className="text-xs text-slate-400">
              User Management — GSU Timetable System
            </p>
          </div>

          <div className="flex items-center gap-2">
            <a
              href="/officer"
              className="px-3 py-2 text-xs font-bold border border-blue-200 text-blue-600 rounded hover:bg-blue-50"
            >
              OFFICER PANEL
            </a>

            <button
              onClick={logout}
              className="px-3 py-2 text-xs font-bold border border-red-300 text-red-600 rounded hover:bg-red-50"
            >
              LOGOUT
            </button>
          </div>
        </div>
      </header>

      <main className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-6">
        {error && (
          <div role="alert" className="bg-red-50 text-red-700 text-sm p-3 rounded mb-4 border border-red-200">
            {error}
          </div>
        )}

        {success && (
          <div role="status" className="bg-green-50 text-green-700 text-sm p-3 rounded mb-4 border border-green-200">
            {success}
          </div>
        )}

        <div className="grid grid-cols-2 lg:grid-cols-4 gap-3 mb-6">
          {ROLES.map(role => (
            <button
              key={role}
              onClick={() => setFilterRole(
                filterRole === role ? '' : role
              )}
              className={`text-left rounded-lg bg-white border p-4 ${
                filterRole === role
                  ? 'border-blue-600'
                  : 'border-slate-200'
              }`}
            >
              <p className="text-xs font-bold text-slate-500">
                {roleLabel(role)}
              </p>

              <p className="mt-2 text-2xl font-bold text-slate-800">
                {users.filter(u => u.role === role).length}
              </p>
            </button>
          ))}
        </div>

        <div className="grid grid-cols-1 lg:grid-cols-5 gap-6">
          <section className="lg:col-span-2">
            <div className="bg-white border border-slate-200 rounded-lg p-5 shadow-sm">
              <h2 className="text-sm font-bold text-slate-700 uppercase tracking-wider mb-4">
                Create User
              </h2>

              <form onSubmit={handleCreate}>
                <fieldset disabled={busy} className="space-y-4">
                  <AccountFields
                    form={form}
                    setForm={setForm}
                    departments={departments}
                  />

                  <button
                    type="submit"
                    disabled={
                      busy ||
                      loading ||
                      (
                        requiresDepartment(form.role) &&
                        !departments.length
                      )
                    }
                    className="w-full py-3 bg-blue-600 hover:bg-blue-700 text-white text-xs font-bold rounded disabled:opacity-50"
                  >
                    {busy ? 'PLEASE WAIT...' : 'CREATE USER'}
                  </button>
                </fieldset>
              </form>
            </div>
          </section>

          <section className="lg:col-span-3">
            <div className="bg-white border border-slate-200 rounded-lg shadow-sm">
              <div className="p-4 border-b border-slate-100">
                <div className="flex justify-between items-center mb-3">
                  <h2 className="text-sm font-bold text-slate-700 uppercase tracking-wider">
                    Users ({filteredUsers.length})
                  </h2>

                  <button
                    onClick={fetchAll}
                    disabled={loading || busy}
                    className="text-xs font-bold text-blue-600 disabled:opacity-50"
                  >
                    REFRESH
                  </button>
                </div>

                <div className="grid grid-cols-1 sm:grid-cols-2 gap-2">
                  <input
                    value={search}
                    onChange={e => setSearch(e.target.value)}
                    placeholder="Search users..."
                    aria-label="Search users"
                    className={inputClass}
                  />

                  <select
                    value={filterRole}
                    onChange={e => setFilterRole(e.target.value)}
                    aria-label="Filter by role"
                    className={inputClass}
                  >
                    <option value="">All Roles</option>

                    {ROLES.map(role => (
                      <option key={role} value={role}>
                        {roleLabel(role)}
                      </option>
                    ))}
                  </select>
                </div>
              </div>

              {loading ? (
                <div className="p-8 text-center text-sm text-slate-400">
                  Loading users...
                </div>
              ) : !filteredUsers.length ? (
                <div className="p-8 text-center text-sm text-slate-400">
                  No users found.
                </div>
              ) : (
                <div className="divide-y divide-slate-100">
                  {filteredUsers.map(account => (
                    <div
                      key={account.id}
                      className="flex flex-wrap items-center justify-between gap-3 p-4 hover:bg-slate-50"
                    >
                      <div className="min-w-0 flex-1">
                        <p className="text-sm font-bold text-slate-800 break-all">
                          {account.username}

                          {account.id === user?.id && (
                            <span className="ml-2 text-xs font-normal text-slate-400">
                              (You)
                            </span>
                          )}
                        </p>

                        <p className="text-xs text-slate-500">
                          {account.first_name} {account.last_name}
                        </p>

                        {account.email && (
                          <p className="text-xs text-slate-500 break-all">
                            {account.email}
                          </p>
                        )}

                        {account.phone && (
                          <p className="text-xs text-slate-500">
                            {account.phone}
                          </p>
                        )}

                        <div className="flex flex-wrap gap-2 mt-2">
                          <span className={`text-[10px] font-bold px-2 py-1 rounded ${ROLE_COLORS[account.role] || 'bg-slate-100'}`}>
                            {roleLabel(account.role)}
                          </span>

                          <span className={`text-[10px] font-bold px-2 py-1 rounded ${
                            account.is_active
                              ? 'bg-green-50 text-green-700'
                              : 'bg-red-50 text-red-700'
                          }`}>
                            {account.is_active
                              ? 'ACTIVE'
                              : 'INACTIVE'}
                          </span>
                        </div>

                        {account.department_name && (
                          <p className="mt-1 text-xs text-slate-500">
                            {account.department_name}
                          </p>
                        )}
                      </div>

                      <div className="flex flex-wrap gap-2">
                        <button
                          disabled={busy}
                          onClick={() => {
                            setEditError('');
                            setEditingUser({ ...account });
                          }}
                          className="px-3 py-2 text-[10px] font-bold rounded border border-blue-200 bg-blue-50 text-blue-600 disabled:opacity-50"
                        >
                          EDIT
                        </button>

                        {account.id !== user?.id && (
                          <button
                            disabled={busy}
                            onClick={() => handleToggleActive(account)}
                            className={`px-3 py-2 text-[10px] font-bold rounded border disabled:opacity-50 ${
                              account.is_active
                                ? 'bg-red-50 text-red-600 border-red-200'
                                : 'bg-green-50 text-green-600 border-green-200'
                            }`}
                          >
                            {account.is_active
                              ? 'DEACTIVATE'
                              : 'ACTIVATE'}
                          </button>
                        )}
                      </div>
                    </div>
                  ))}
                </div>
              )}
            </div>
          </section>
        </div>
      </main>

      {editingUser && (
        <div className="fixed inset-0 z-40 flex items-center justify-center bg-slate-950/60 p-4">
          <form
            role="dialog"
            aria-modal="true"
            aria-labelledby="edit-title"
            onSubmit={handleEdit}
            className="w-full max-w-md max-h-[90vh] overflow-y-auto rounded-lg bg-white p-6 shadow-2xl"
          >
            <h2
              id="edit-title"
              className="mb-4 text-sm font-bold text-slate-800"
            >
              EDIT USER
            </h2>

            {editError && (
              <div role="alert" className="mb-4 rounded bg-red-50 p-3 text-sm text-red-700">
                {editError}
              </div>
            )}

            <fieldset disabled={busy}>
              <AccountFields
                form={editingUser}
                setForm={setEditingUser}
                departments={departments}
                editing
                ownAccount={editingUser.id === user?.id}
              />

              <div className="mt-5 flex justify-end gap-2">
                <button
                  type="button"
                  onClick={() => setEditingUser(null)}
                  className="rounded border border-slate-200 px-3 py-2 text-xs font-bold"
                >
                  CANCEL
                </button>

                <button
                  type="submit"
                  className="rounded bg-blue-600 px-3 py-2 text-xs font-bold text-white"
                >
                  {busy ? 'SAVING...' : 'SAVE CHANGES'}
                </button>
              </div>
            </fieldset>
          </form>
        </div>
      )}
    </div>
  );
}
