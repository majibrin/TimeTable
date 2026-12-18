import {
  createContext,
  useState,
  useContext,
  useEffect,
  useCallback,
} from 'react';

import { checkSession, logoutUser } from './AuthActions';

const AuthContext = createContext(null);

export const AuthProvider = ({ children }) => {
  const [user, setUser] = useState(null);
  const [loading, setLoading] = useState(true);
  const [sessionError, setSessionError] = useState('');

  const restore = useCallback(() => {
    return checkSession(
      setUser,
      setLoading,
      setSessionError
    );
  }, []);

  const logout = useCallback(async () => {
    setUser(null);
    setSessionError('');
    return logoutUser();
  }, []);

  useEffect(() => {
    const handleExpiry = () => {
      setUser(null);
      setLoading(false);
      setSessionError('');
    };

    const handleStorage = event => {
      if (event.key === 'token' && !event.newValue) {
        handleExpiry();
      }
    };

    window.addEventListener(
      'jadwal:session-expired',
      handleExpiry
    );

    window.addEventListener('storage', handleStorage);

    restore();

    return () => {
      window.removeEventListener(
        'jadwal:session-expired',
        handleExpiry
      );

      window.removeEventListener('storage', handleStorage);
    };
  }, [restore]);

  return (
    <AuthContext.Provider value={{
      user,
      setUser,
      loading,
      setLoading,
      sessionError,
      restore,
      logout,
    }}>
      {children}
    </AuthContext.Provider>
  );
};

export const useAuth = () => useContext(AuthContext);
