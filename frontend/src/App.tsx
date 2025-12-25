/**
 * IMDRS V2.0 Main Application Component
 *
 * Defines the application layout and routing structure.
 * Includes protected routes, lazy loading, and theme management.
 */

import React, { Suspense, lazy, useEffect } from 'react';
import { Routes, Route, Navigate } from 'react-router-dom';
import { useDispatch, useSelector } from 'react-redux';

import { RootState, AppDispatch } from './store';
import { checkAuth } from './store/slices/authSlice';

import Layout from './components/layout/Layout';
import LoadingSpinner from './components/common/LoadingSpinner';
import ProtectedRoute from './components/auth/ProtectedRoute';

// Lazy load pages for code splitting
const Dashboard = lazy(() => import('./pages/Dashboard'));
const RadarView = lazy(() => import('./pages/RadarView'));
const SkillDetail = lazy(() => import('./pages/SkillDetail'));
const IndustryDetail = lazy(() => import('./pages/IndustryDetail'));
const ComparisonTool = lazy(() => import('./pages/ComparisonTool'));
const PersonalDashboard = lazy(() => import('./pages/PersonalDashboard'));
const Recommendations = lazy(() => import('./pages/Recommendations'));
const Workspaces = lazy(() => import('./pages/Workspaces'));
const Alerts = lazy(() => import('./pages/Alerts'));
const Search = lazy(() => import('./pages/Search'));
const Profile = lazy(() => import('./pages/Profile'));
const Login = lazy(() => import('./pages/Login'));
const Register = lazy(() => import('./pages/Register'));
const NotFound = lazy(() => import('./pages/NotFound'));

/**
 * Main App component with routing and authentication.
 */
const App: React.FC = () => {
  const dispatch = useDispatch<AppDispatch>();
  const { isInitialized } = useSelector((state: RootState) => state.auth);

  // Check authentication status on mount
  useEffect(() => {
    dispatch(checkAuth());
  }, [dispatch]);

  // Show loading state while checking auth
  if (!isInitialized) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-secondary-50 dark:bg-secondary-900">
        <LoadingSpinner size="large" />
      </div>
    );
  }

  return (
    <Suspense
      fallback={
        <div className="min-h-screen flex items-center justify-center bg-secondary-50 dark:bg-secondary-900">
          <LoadingSpinner size="large" />
        </div>
      }
    >
      <Routes>
        {/* Public routes */}
        <Route path="/login" element={<Login />} />
        <Route path="/register" element={<Register />} />

        {/* Protected routes with layout */}
        <Route
          element={
            <ProtectedRoute>
              <Layout />
            </ProtectedRoute>
          }
        >
          <Route path="/" element={<Navigate to="/dashboard" replace />} />
          <Route path="/dashboard" element={<Dashboard />} />
          <Route path="/radar" element={<RadarView />} />
          <Route path="/skills/:id" element={<SkillDetail />} />
          <Route path="/industries/:id" element={<IndustryDetail />} />
          <Route path="/compare" element={<ComparisonTool />} />
          <Route path="/personal" element={<PersonalDashboard />} />
          <Route path="/recommendations" element={<Recommendations />} />
          <Route path="/workspaces" element={<Workspaces />} />
          <Route path="/workspaces/:id" element={<Workspaces />} />
          <Route path="/alerts" element={<Alerts />} />
          <Route path="/search" element={<Search />} />
          <Route path="/profile" element={<Profile />} />
        </Route>

        {/* 404 page */}
        <Route path="*" element={<NotFound />} />
      </Routes>
    </Suspense>
  );
};

export default App;
