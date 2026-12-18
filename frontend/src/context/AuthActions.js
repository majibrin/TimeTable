import API, {
  storeSession,
  clearSession,
  refreshAccessToken,
  getSessionVersion,
} from '../api/client';

export const getErrorMessage = (
  error,
  fallback = 'Something went wrong.'
) => {
  const data = error.response?.data;

  if (!error.response) {
    return error.code === 'ECONNABORTED'
      ? 'The server is taking too long. Please try again.'
      : 'Unable to connect to the server. Check your connection.';
  }

  if (typeof data === 'string') return fallback;

  if (typeof data?.error === 'string') return data.error;
  if (typeof data?.detail === 'string') return data.detail;

  if (data && typeof data === 'object') {
    for (const [field, messages] of Object.entries(data)) {
      if (Array.isArray(messages) && messages.length) {
        const label = field.replaceAll('_', ' ');

        return field === 'non_field_errors'
          ? String(messages[0])
          : `${label}: ${messages[0]}`;
      }

      if (typeof messages === 'string') return messages;
    }
  }

  return fallback;
};

let sessionCheckPromise = null;

const restoreSession = async () => {
  const access = localStorage.getItem('token');
  const refresh = localStorage.getItem('refresh_token');

  if (!access && !refresh) return null;

  if (!access && refresh) {
    await refreshAccessToken();
  }

  const response = await API.get('');
  return response.data;
};

export const checkSession = async (
  setUser,
  setLoading,
  setSessionError
) => {
  const version = getSessionVersion();

  setLoading(true);
  setSessionError('');

  try {
    if (!sessionCheckPromise) {
      sessionCheckPromise = restoreSession()
        .finally(() => {
          sessionCheckPromise = null;
        });
    }

    const user = await sessionCheckPromise;

    if (version === getSessionVersion()) {
      setUser(user);
    }
  } catch (error) {
    if (version !== getSessionVersion()) return;

    setUser(null);

    if ([400, 401, 403].includes(error.response?.status)) {
      clearSession();
    } else {
      setSessionError(
        getErrorMessage(error, 'Unable to restore your session.')
      );
    }
  } finally {
    setLoading(false);
  }
};

export const loginUser = async (
  identifier,
  password,
  setUser
) => {
  try {
    const { data } = await API.post('auth/login/', {
      identifier: identifier.trim(),
      password,
    });

    const { access, refresh, ...user } = data;

    storeSession(access, refresh);
    setUser(user);

    return { success: true, role: user.role };
  } catch (error) {
    return {
      success: false,
      error: getErrorMessage(error, 'Login failed.'),
    };
  }
};

export const logoutUser = async () => {
  const refresh = localStorage.getItem('refresh_token');

  clearSession();

  if (refresh) {
    try {
      await API.post(
        'auth/logout/',
        { refresh },
        { timeout: 10000 }
      );
    } catch {
      return false;
    }
  }

  return true;
};
