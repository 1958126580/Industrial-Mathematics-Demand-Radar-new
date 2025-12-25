/**
 * IMDRS V2.0 主应用组件
 *
 * 定义应用程序的布局和路由结构。
 * 包括受保护路由、懒加载和主题管理。
 */

import React, { Suspense, lazy, useEffect } from 'react';
import { Routes, Route, Navigate } from 'react-router-dom';
import { useDispatch, useSelector } from 'react-redux';

import { RootState, AppDispatch } from './store';
import { checkAuth } from './store/slices/authSlice';

import Layout from './components/layout/Layout';
import LoadingSpinner from './components/common/LoadingSpinner';
import ProtectedRoute from './components/auth/ProtectedRoute';

// 懒加载页面以实现代码分割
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
 * 带路由和身份验证的主 App 组件。
 */
const App: React.FC = () => {
  const dispatch = useDispatch<AppDispatch>();
  const { isInitialized } = useSelector((state: RootState) => state.auth);

  // 挂载时检查身份验证状态
  useEffect(() => {
    dispatch(checkAuth());
  }, [dispatch]);

  // 检查身份验证时显示加载状态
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
        {/* 公开路由 */}
        <Route path="/login" element={<Login />} />
        <Route path="/register" element={<Register />} />

        {/* 带布局的受保护路由 */}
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

        {/* 404 页面 */}
        <Route path="*" element={<NotFound />} />
      </Routes>
    </Suspense>
  );
};

export default App;
