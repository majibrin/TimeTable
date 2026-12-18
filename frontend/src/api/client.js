import axios from 'axios';

const baseURL = (
  import.meta.env.VITE_API_URL || 'http://localhost:8000/'
).replace(/\/+$/, '') + '/';

const PUBLIC_ENDPOINTS = new Set([
  'auth/login',
  'auth/refresh',
  'auth/logout',
  'register',
]);

const options = {
  baseURL,
  timeout: 90000,
  headers: { 'Content-Type': 'application/json' },
};

const API = axios.create(options);
const publicAPI = axios.create(options);

let refreshPromise = null;
let sessionVersion = 0;

const isPublic = (config) => {
  const path = (config.url || '')
    .split('?')[0]
    .replace(/^\/+|\/+$/g, '');

  return PUBLIC_ENDPOINTS.has(path) ||
    (path === 'departments' &&
      config.method?.toLowerCase() === 'get');
};

export const storeSession = (access, refresh) => {
  sessionVersion += 1;
  localStorage.setItem('token', access);
  localStorage.setItem('refresh_token', refresh);
};

export const clearSession = () => {
  sessionVersion += 1;
  localStorage.removeItem('token');
  localStorage.removeItem('refresh_token');
  window.dispatchEvent(new Event('jadwal:session-expired'));
};

export const getSessionVersion = () => sessionVersion;

export const refreshAccessToken = async () => {
  if (refreshPromise) return refreshPromise;

  const refresh = localStorage.getItem('refresh_token');

  if (!refresh) {
    clearSession();
    throw new Error('Session expired.');
  }

  const version = sessionVersion;

  refreshPromise = publicAPI.post('auth/refresh/', { refresh })
    .then(({ data }) => {
      if (version !== sessionVersion) {
        throw new Error('Session changed.');
      }

      localStorage.setItem('token', data.access);

      if (data.refresh) {
        localStorage.setItem('refresh_token', data.refresh);
      }

      return data.access;
    })
    .catch(error => {
      if (
        version === sessionVersion &&
        [400, 401, 403].includes(error.response?.status)
      ) {
        clearSession();
      }

      throw error;
    })
    .finally(() => {
      refreshPromise = null;
    });

  return refreshPromise;
};

API.interceptors.request.use(config => {
  config.headers.delete('Authorization');
  config._sessionVersion = sessionVersion;

  const token = localStorage.getItem('token');

  if (token && !isPublic(config)) {
    config.headers.set('Authorization', `Bearer ${token}`);
  }

  return config;
});

API.interceptors.response.use(
  response => response,
  async error => {
    const original = error.config;

    if (
      !original ||
      error.response?.status !== 401 ||
      isPublic(original) ||
      original._sessionVersion !== sessionVersion
    ) {
      return Promise.reject(error);
    }

    if (original._retry) {
      clearSession();
      return Promise.reject(error);
    }

    original._retry = true;

    const current = localStorage.getItem('token');
    const sent = original.headers.get('Authorization');

    if (current && sent !== `Bearer ${current}`) {
      return API(original);
    }

    try {
      await refreshAccessToken();

      if (original._sessionVersion !== sessionVersion) {
        return Promise.reject(error);
      }

      return API(original);
    } catch (refreshError) {
      return Promise.reject(refreshError);
    }
  }
);

export default API;
