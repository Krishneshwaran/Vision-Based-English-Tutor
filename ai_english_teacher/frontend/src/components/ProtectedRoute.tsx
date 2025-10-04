import React from 'react';
import { Navigate, useLocation } from 'react-router-dom';
import { useAuth } from '../contexts/AuthContext';

interface ProtectedRouteProps {
  children: React.ReactNode;
}

const ProtectedRoute: React.FC<ProtectedRouteProps> = ({ children }) => {
  const { isAuthenticated, user } = useAuth();
  const location = useLocation();

  if (!isAuthenticated) {
    return <Navigate to="/" state={{ from: location }} replace />;
  }

  // If user doesn't have a level set, redirect to level selection
  if (user && !user.level && location.pathname !== '/level-selection') {
    return <Navigate to="/level-selection" replace />;
  }

  return <>{children}</>;
};

export default ProtectedRoute;