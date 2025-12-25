/**
 * IMDRS V2.0 侧边栏导航组件
 *
 * 主导航侧边栏，包含：
 * - 导航链接
 * - 可折叠模式
 * - 活动状态高亮
 * - 用户快捷操作
 */

import React from 'react';
import { NavLink, useLocation } from 'react-router-dom';
import { motion, AnimatePresence } from 'framer-motion';
import {
  FiHome,
  FiTarget,
  FiTrendingUp,
  FiLayers,
  FiUsers,
  FiBell,
  FiSearch,
  FiUser,
  FiChevronLeft,
  FiChevronRight,
  FiBarChart2,
  FiGrid,
} from 'react-icons/fi';

interface SidebarProps {
  isOpen: boolean;
  isCollapsed: boolean;
  onClose: () => void;
  onToggleCollapse: () => void;
}

// 导航项配置
const navItems = [
  { to: '/dashboard', icon: FiHome, label: 'Dashboard' },
  { to: '/radar', icon: FiTarget, label: 'Radar View' },
  { to: '/compare', icon: FiBarChart2, label: 'Compare' },
  { to: '/personal', icon: FiUser, label: 'My Profile' },
  { to: '/recommendations', icon: FiTrendingUp, label: 'Recommendations' },
  { to: '/workspaces', icon: FiUsers, label: 'Workspaces' },
  { to: '/alerts', icon: FiBell, label: 'Alerts' },
  { to: '/search', icon: FiSearch, label: 'Search' },
];

/**
 * 带有可折叠功能的侧边栏导航组件。
 */
const Sidebar: React.FC<SidebarProps> = ({
  isOpen,
  isCollapsed,
  onClose,
  onToggleCollapse,
}) => {
  const location = useLocation();

  // 判断导航项是否处于活动状态
  const isActive = (path: string) => {
    if (path === '/dashboard') {
      return location.pathname === '/' || location.pathname === '/dashboard';
    }
    return location.pathname.startsWith(path);
  };

  return (
    <AnimatePresence>
      {/* 侧边栏容器 */}
      <motion.aside
        initial={{ x: -300 }}
        animate={{ x: isOpen ? 0 : -300 }}
        exit={{ x: -300 }}
        transition={{ type: 'spring', damping: 25, stiffness: 200 }}
        className={`
          fixed top-0 left-0 z-40 h-screen
          bg-white dark:bg-secondary-800
          border-r border-secondary-200 dark:border-secondary-700
          transition-all duration-300
          ${isCollapsed ? 'w-16' : 'w-64'}
          ${isOpen ? 'translate-x-0' : '-translate-x-full'}
          lg:translate-x-0
        `}
      >
        {/* Logo 区域 */}
        <div className="flex items-center justify-between h-16 px-4 border-b border-secondary-200 dark:border-secondary-700">
          {!isCollapsed && (
            <div className="flex items-center gap-2">
              <FiGrid className="w-8 h-8 text-primary-600" />
              <span className="text-lg font-bold text-secondary-900 dark:text-secondary-100">
                IMDRS
              </span>
            </div>
          )}
          {isCollapsed && (
            <FiGrid className="w-8 h-8 text-primary-600 mx-auto" />
          )}

          {/* 折叠切换按钮（仅桌面端） */}
          <button
            onClick={onToggleCollapse}
            className="hidden lg:flex items-center justify-center w-8 h-8 rounded-md hover:bg-secondary-100 dark:hover:bg-secondary-700 transition-colors"
            aria-label={isCollapsed ? 'Expand sidebar' : 'Collapse sidebar'}
          >
            {isCollapsed ? (
              <FiChevronRight className="w-4 h-4 text-secondary-600 dark:text-secondary-400" />
            ) : (
              <FiChevronLeft className="w-4 h-4 text-secondary-600 dark:text-secondary-400" />
            )}
          </button>
        </div>

        {/* 导航链接 */}
        <nav className="flex-1 overflow-y-auto py-4">
          <ul className="space-y-1 px-2">
            {navItems.map((item) => (
              <li key={item.to}>
                <NavLink
                  to={item.to}
                  onClick={() => {
                    // 导航后在移动端关闭侧边栏
                    if (window.innerWidth < 1024) {
                      onClose();
                    }
                  }}
                  className={({ isActive: active }) => `
                    flex items-center gap-3 px-3 py-2.5 rounded-lg
                    transition-colors duration-200
                    ${
                      active || isActive(item.to)
                        ? 'bg-primary-50 dark:bg-primary-900/20 text-primary-600 dark:text-primary-400'
                        : 'text-secondary-700 dark:text-secondary-300 hover:bg-secondary-100 dark:hover:bg-secondary-700'
                    }
                    ${isCollapsed ? 'justify-center' : ''}
                  `}
                  title={isCollapsed ? item.label : undefined}
                >
                  <item.icon className="w-5 h-5 flex-shrink-0" />
                  {!isCollapsed && (
                    <span className="font-medium">{item.label}</span>
                  )}
                </NavLink>
              </li>
            ))}
          </ul>
        </nav>

        {/* 底部区域 */}
        <div className="border-t border-secondary-200 dark:border-secondary-700 p-4">
          {!isCollapsed && (
            <div className="text-xs text-secondary-500 dark:text-secondary-400">
              IMDRS v2.0
            </div>
          )}
        </div>
      </motion.aside>
    </AnimatePresence>
  );
};

export default Sidebar;
