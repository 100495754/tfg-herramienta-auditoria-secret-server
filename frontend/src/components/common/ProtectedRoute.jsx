
import { Navigate, Outlet } from 'react-router-dom';
import { useEffect, useState } from 'react';
import { clearSession, fetchRefreshToken, isTokenExpired } from '../services/api';

export const ProtectedRoute = () => {
  const [authStatus, setAuthStatus] = useState('checking');

  useEffect(() => {
    let isMounted = true;

    const validateSession = async () => {
      const token = localStorage.getItem('token');
      const refreshToken = localStorage.getItem('refresh_token');

      if (!token && !refreshToken) {
        clearSession();
        if (isMounted) setAuthStatus('unauthenticated');
        return;
      }

      if (token && !isTokenExpired(token)) {
        if (isMounted) setAuthStatus('authenticated');
        return;
      }

      if (refreshToken) {
        try {
          await fetchRefreshToken();
          if (isMounted) setAuthStatus('authenticated');
          return;
        } catch {
          clearSession();
          if (isMounted) setAuthStatus('unauthenticated');
          return;
        }
      }

      clearSession();
      if (isMounted) setAuthStatus('unauthenticated');
    };

    validateSession();

    return () => {
      isMounted = false;
    };
  }, []);

  if (authStatus === 'checking') {
    return null;
  }

  if (authStatus === 'unauthenticated') {
    return <Navigate to="/login" replace />;
  }

  return <Outlet />;
};
