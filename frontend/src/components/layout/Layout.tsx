/**
 * IMDRS V2.0 主布局组件
 *
 * 提供应用程序外壳，包含：
 * - 侧边栏导航
 * - 顶部标题栏
 * - 主内容区域
 * - 响应式设计
 */

import React from 'react';
import { Outlet } from 'react-router-dom';
import { useSelector, useDispatch } from 'react-redux';

import { RootState } from '@/store';
import { toggleSidebar, toggleSidebarCollapse } from '@/store/slices/uiSlice';
import Sidebar from './Sidebar';
import Header from './Header';

/**
 * 包含侧边栏和标题栏的主应用布局。
 */
const Layout: React.FC = () => {
  const dispatch = useDispatch();
  const { isSidebarOpen, isSidebarCollapsed } = useSelector(
    (state: RootState) => state.ui
  );

  return (
    <div className="min-h-screen bg-secondary-50 dark:bg-secondary-900">
      {/* 侧边栏 */}
      <Sidebar
        isOpen={isSidebarOpen}
        isCollapsed={isSidebarCollapsed}
        onClose={() => dispatch(toggleSidebar())}
        onToggleCollapse={() => dispatch(toggleSidebarCollapse())}
      />

      {/* 主内容区域 */}
      <div
        className={`
          transition-all duration-300
          ${isSidebarCollapsed ? 'lg:ml-16' : 'lg:ml-64'}
        `}
      >
        {/* 标题栏 */}
        <Header onMenuClick={() => dispatch(toggleSidebar())} />

        {/* 页面内容 */}
        <main className="p-4 lg:p-6 min-h-[calc(100vh-4rem)]">
          <Outlet />
        </main>
      </div>

      {/* 移动端侧边栏遮罩层 */}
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
