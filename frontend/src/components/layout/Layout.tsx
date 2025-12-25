/**
 * IMDRS V2.0 Main Layout Component
 *
 * Provides the application shell with:
 * - Sidebar navigation
 * - Top header bar
 * - Main content area
 * - Responsive design
 */

import React from 'react';
import { Outlet } from 'react-router-dom';
import { useSelector, useDispatch } from 'react-redux';

import { RootState } from '@/store';
import { toggleSidebar, toggleSidebarCollapse } from '@/store/slices/uiSlice';
import Sidebar from './Sidebar';
import Header from './Header';

/**
 * Main application layout with sidebar and header.
 */
const Layout: React.FC = () => {
  const dispatch = useDispatch();
  const { isSidebarOpen, isSidebarCollapsed } = useSelector(
    (state: RootState) => state.ui
  );

  return (
    <div className="min-h-screen bg-secondary-50 dark:bg-secondary-900">
      {/* Sidebar */}
      <Sidebar
        isOpen={isSidebarOpen}
        isCollapsed={isSidebarCollapsed}
        onClose={() => dispatch(toggleSidebar())}
        onToggleCollapse={() => dispatch(toggleSidebarCollapse())}
      />

      {/* Main content area */}
      <div
        className={`
          transition-all duration-300
          ${isSidebarCollapsed ? 'lg:ml-16' : 'lg:ml-64'}
        `}
      >
        {/* Header */}
        <Header onMenuClick={() => dispatch(toggleSidebar())} />

        {/* Page content */}
        <main className="p-4 lg:p-6 min-h-[calc(100vh-4rem)]">
          <Outlet />
        </main>
      </div>

      {/* Mobile sidebar overlay */}
      {isSidebarOpen && (
        <div
          className="fixed inset-0 bg-black/50 z-30 lg:hidden"
          onClick={() => dispatch(toggleSidebar())}
          aria-hidden="true"
        />
      )}
    </div>
  );
};

export default Layout;
