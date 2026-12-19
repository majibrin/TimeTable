import JadwalLogo from '../components/JadwalLogo';
import { useEffect, useState, useCallback } from 'react';
import { Link, useNavigate } from 'react-router-dom';

import API from '../api/client';
import { getErrorMessage } from '../context/AuthActions';

const INITIAL_FORM = {
  username: '',
  first_name: '',
  last_name: '',
  email: '',
  phone: '',
  password: '',
  confirm_password: '',
  department: '',
};

const inputClass = 'w-full rounded border border-slate-300 bg-slate-50 px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-indigo-600';

const labelClass = 'block mb-1 text-xs font-bold uppercase tracking-wider text-slate-700';

export default function Signup() {
  const [departments, setDepartments] = useState([]);
  const [form, setForm] = useState(INITIAL_FORM);
  const [error, setError] = useState('');
  const [departmentError, setDepartmentError] = useState('');
  const [loadingDepartments, setLoadingDepartments] = useState(true);
  const [submitting, setSubmitting] = useState(false);
  const [showPassword, setShowPassword] = useState(false);

  const navigate = useNavigate();

  const loadDepartments = useCallback(async () => {
    setLoadingDepartments(true);
    setDepartmentError('');

    try {
      const { data } = await API.get('departments/');
      setDepartments(data);
    } catch (err) {
      setDepartmentError(
        getErrorMessage(err, 'Failed to load departments.')
      );
    } finally {
      setLoadingDepartments(false);
    }
  }, []);

  useEffect(() => {
    loadDepartments();
  }, [loadDepartments]);

  const update = event => {
    const { name, value } = event.target;

    setForm(previous => ({
      ...previous,
      [name]: value,
    }));
  };

  const handleSubmit = async event => {
    event.preventDefault();

    if (submitting) return;

    setError('');

    if (form.password !== form.confirm_password) {
      setError('Passwords do not match.');
      return;
    }

    setSubmitting(true);

    try {
      await API.post('register/', {
        username: form.username.trim(),
        first_name: form.first_name.trim(),
        last_name: form.last_name.trim(),
        email: form.email.trim() || null,
        phone: form.phone.trim() || null,
        password: form.password,
        department: Number(form.department),
      });

      navigate('/login', {
        replace: true,
        state: {
          message: 'Account created. Please sign in.',
        },
      });
    } catch (err) {
      setError(getErrorMessage(err, 'Registration failed.'));
    } finally {
      setSubmitting(false);
    }
  };

  const fields = [
    {
      name: 'first_name',
      label: 'First name',
      autoComplete: 'given-name',
      required: true,
    },
    {
      name: 'last_name',
      label: 'Last name',
      autoComplete: 'family-name',
      required: true,
    },
    {
      name: 'username',
      label: 'Username',
      autoComplete: 'username',
      required: true,
      minLength: 3,
    },
    {
      name: 'email',
      label: 'Email (optional)',
      type: 'email',
      autoComplete: 'email',
    },
    {
      name: 'phone',
      label: 'Phone (optional)',
      type: 'tel',
      autoComplete: 'tel',
    },
  ];

  return (
    <div className="flex min-h-screen items-center justify-center bg-slate-50 p-4">
      <form
        onSubmit={handleSubmit}
        className="w-full max-w-lg rounded-lg border border-slate-200 bg-white p-6 sm:p-8 shadow-md"
      >
        <header className="flex flex-col items-center mb-6">
          <JadwalLogo
            size={68}
            animated={submitting || loadingDepartments}
          />

          <h1 className="mt-3 text-2xl font-black tracking-[0.25em] text-slate-900">
            JADWAL
          </h1>

          <p className="mt-1 text-[10px] font-semibold uppercase tracking-[0.2em] text-indigo-600">
            Optimizing Order
          </p>

          <div className="w-12 h-px bg-slate-200 my-5" />

          <h2 className="text-lg font-bold tracking-wider text-slate-800">
            STUDENT SIGNUP
          </h2>
        </header>

        {error && (
          <div role="alert" className="mb-4 rounded border-l-4 border-red-600 bg-red-50 p-3 text-sm text-red-700">
            {error}
          </div>
        )}

        <fieldset disabled={submitting} className="space-y-4">
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            {fields.map(field => (
              <div
                key={field.name}
                className={field.name === 'username' ? 'sm:col-span-2' : ''}
              >
                <label htmlFor={field.name} className={labelClass}>
                  {field.label}
                </label>

                <input
                  id={field.name}
                  name={field.name}
                  type={field.type || 'text'}
                  autoComplete={field.autoComplete}
                  required={field.required}
                  minLength={field.minLength}
                  value={form[field.name]}
                  onChange={update}
                  className={inputClass}
                />
              </div>
            ))}
          </div>

          <p className="text-xs text-slate-500">
            Phone login requires verification. You can sign in
            with your username or email after registration.
          </p>

          <div>
            <label htmlFor="department" className={labelClass}>
              Department
            </label>

            <select
              id="department"
              name="department"
              value={form.department}
              onChange={update}
              required
              disabled={loadingDepartments || !!departmentError}
              className={inputClass}
            >
              <option value="">
                {loadingDepartments
                  ? 'Loading departments...'
                  : 'Select department'}
              </option>

              {departments.map(department => (
                <option
                  key={department.id}
                  value={department.id}
                >
                  {department.name}
                </option>
              ))}
            </select>

            {departmentError && (
              <div className="mt-2 text-xs text-red-600">
                {departmentError}

                <button
                  type="button"
                  onClick={loadDepartments}
                  className="ml-2 font-bold text-indigo-600"
                >
                  RETRY
                </button>
              </div>
            )}
          </div>

          <div>
            <label htmlFor="password" className={labelClass}>
              Password
            </label>

            <input
              id="password"
              name="password"
              type={showPassword ? 'text' : 'password'}
              autoComplete="new-password"
              value={form.password}
              onChange={update}
              required
              minLength={8}
              className={inputClass}
            />

            <p className="mt-1 text-xs text-slate-500">
              At least 8 characters. Avoid common passwords.
            </p>
          </div>

          <div>
            <label htmlFor="confirm_password" className={labelClass}>
              Confirm password
            </label>

            <input
              id="confirm_password"
              name="confirm_password"
              type={showPassword ? 'text' : 'password'}
              autoComplete="new-password"
              value={form.confirm_password}
              onChange={update}
              required
              minLength={8}
              className={inputClass}
            />
          </div>

          <label className="flex items-center gap-2 text-xs text-slate-600">
            <input
              type="checkbox"
              checked={showPassword}
              onChange={e => setShowPassword(e.target.checked)}
            />
            Show passwords
          </label>

          <button
            type="submit"
            disabled={
              submitting ||
              loadingDepartments ||
              !!departmentError ||
              !departments.length
            }
            className="w-full rounded bg-indigo-600 hover:bg-indigo-700 py-3 text-sm font-bold tracking-widest text-white disabled:opacity-50"
          >
            {submitting
              ? 'CREATING ACCOUNT...'
              : 'CREATE ACCOUNT'}
          </button>
        </fieldset>

        <p className="mt-5 text-center text-xs text-slate-500">
          <Link to="/login" className="font-bold text-indigo-600">
            BACK TO LOGIN
          </Link>
        </p>
      </form>
    </div>
  );
}
