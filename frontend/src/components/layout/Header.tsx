/**
 * IMDRS V2.0 Header Component
 *
 * Top navigation bar with:
 * - Mobile menu toggle
 * - Search bar
 * - Theme toggle
 * - Notifications
 * - User menu
 */

import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { useSelector, useDispatch } from 'react-redux';
import { motion, AnimatePresence } from 'framer-motion';
import {
  FiMenu,
  FiSearch,
  FiSun,
  FiMoon,
  FiBell,
  FiUser,
  FiLogOut,
  FiSettings,
} from 'react-icons/fi';

import { RootState, AppDispatch } from '@/store';
import { toggleTheme, setSearchOpen } from '@/store/slices/uiSlice';
import { logout } from '@/store/slices/authSlice';

interface HeaderProps {
  onMenuClick: () => void;
}

/**
 * Application header with navigation controls.
 */
const Header: React.FC<HeaderProps> = ({ onMenuClick }) => {
  const navigate = useNavigate();
  const dispatch = useDispatch<AppDispatch>();

  const { theme } = useSelector((state: RootState) => state.ui);
  const { user } = useSelector((state: RootState) => state.auth);
  const { unreadCount } = useSelector((state: RootState) => state.alerts);

  const [isUserMenuOpen, setIsUserMenuOpen] = useState(false);

  // Handle logout
  const handleLogout = async () => {
    await dispatch(logout());
    navigate('/login');
  };

  return (
    <header className="sticky top-0 z-20 h-16 bg-white dark:bg-secondary-800 border-b border-secondary-200 dark:border-secondary-700">
      <div className="flex items-center justify-between h-full px-4 lg:px-6">
        {/* Left section */}
        <div className="flex items-center gap-4">
          {/* Mobile menu button */}
          <button
            onClick={onMenuClick}
            className="lg:hidden p-2 rounded-md hover:bg-secondary-100 dark:hover:bg-secondary-700 transition-colors"
            aria-label="Toggle menu"
          >
            <FiMenu className="w-5 h-5 text-secondary-600 dark:text-secondary-400" />
          </button>

          {/* Search button */}
          <button
            onClick={() => dispatch(setSearchOpen(true))}
            className="flex items-center gap-2 px-3 py-2 rounded-md bg-secondary-100 dark:bg-secondary-700 text-secondary-500 dark:text-secondary-400 hover:bg-secondary-200 dark:hover:bg-secondary-600 transition-colors"
          >
            <FiSearch className="w-4 h-4" />
            <span className="hidden sm:inline text-sm">Search...</span>
            <kbd className="hidden md:inline-flex items-center px-2 py-0.5 text-xs font-medium bg-secondary-200 dark:bg-secondary-600 rounded">
              /
            </kbd>
          </button>
        </div>

        {/* Right section */}
        <div className="flex items-center gap-2">
          {/* Theme toggle */}
          <button
            onClick={() => dispatch(toggleTheme())}
            className="p-2 rounded-md hover:bg-secondary-100 dark:hover:bg-secondary-700 transition-colors"
            aria-label={`Switch to ${theme === 'dark' ? 'light' : 'dark'} mode`}
          >
            {theme === 'dark' ? (
              <FiSun className="w-5 h-5 text-secondary-600 dark:text-secondary-400" />
            ) : (
              <FiMoon className="w-5 h-5 text-secondary-600 dark:text-secondary-400" />
            )}
          </button>

          {/* Notifications */}
          <button
            onClick={() => navigate('/alerts')}
            className="relative p-2 rounded-md hover:bg-secondary-100 dark:hover:bg-secondary-700 transition-colors"
            aria-label="Notifications"
          >
            <FiBell className="w-5 h-5 text-secondary-600 dark:text-secondary-400" />
            {unreadCount > 0 && (
              <span className="absolute top-1 right-1 w-4 h-4 text-xs font-medium text-white bg-danger-500 rounded-full flex items-center justify-center">
                {unreadCount > 9 ? '9+' : unreadCount}
              </span>
            )}
          </button>

          {/* User menu */}
          <div className="relative">
            <button
              onClick={() => setIsUserMenuOpen(!isUserMenuOpen)}
              className="flex items-center gap-2 p-2 rounded-md hover:bg-secondary-100 dark:hover:bg-secondary-700 transition-colors"
              aria-label="User menu"
            >
              <div className="w-8 h-8 rounded-full bg-primary-100 dark:bg-primary-900/30 flex items-center justify-center">
                {user?.avatarUrl ? (
                  <img
                    src={user.avatarUrl}
                    alt={user.fullName}
                    className="w-8 h-8 rounded-full object-cover"
                  />
                ) : (
                  <FiUser className="w-4 h-4 text-primary-600 dark:text-primary-400" />
                )}
              </div>
              <span className="hidden sm:inline text-sm font-medium text-secondary-700 dark:text-secondary-300">
                {user?.fullName?.split(' ')[0]}
              </span>
            </button>

            {/* Dropdown menu */}
            <AnimatePresence>
              {isUserMenuOpen && (
                <>
                  {/* Backdrop */}
                  <div
                    className="fixed inset-0 z-10"
                    onClick={() => setIsUserMenuOpen(false)}
                  />

                  {/* Menu */}
                  <motion.div
                    initial={{ opacity: 0, y: -10 }}
                    animate={{ opacity: 1, y: 0 }}
                    exit={{ opacity: 0, y: -10 }}
                    transition={{ duration: 0.15 }}
                    className="absolute right-0 mt-2 w-56 py-2 bg-white dark:bg-secondary-800 rounded-lg shadow-lg border border-secondary-200 dark:border-secondary-700 z-20"
                  >
                    {/* User info */}
                    <div className="px-4 py-2 border-b border-secondary-200 dark:border-secondary-700">
                      <p className="text-sm font-medium text-secondary-900 dark:text-secondary-100">
                        {user?.fullName}
                      </p>
                      <p className="text-xs text-secondary-500 dark:text-secondary-400">
                        {user?.email}
                      </p>
                    </div>

                    {/* Menu items */}
                    <div className="py-1">
                      <button
                        onClick={() => {
                          setIsUserMenuOpen(false);
                          navigate('/profile');
                        }}
                        className="flex items-center gap-2 w-full px-4 py-2 text-sm text-secondary-700 dark:text-secondary-300 hover:bg-secondary-100 dark:hover:bg-secondary-700"
                      >
                        <FiUser className="w-4 h-4" />
                        Profile
                      </button>
                      <button
                        onClick={() => {
                          setIsUserMenuOpen(false);
                          navigate('/profile?tab=settings');
                        }}
                        className="flex items-center gap-2 w-full px-4 py-2 text-sm text-secondary-700 dark:text-secondary-300 hover:bg-secondary-100 dark:hover:bg-secondary-700"
                      >
                        <FiSettings className="w-4 h-4" />
                        Settings
                      </button>
                    </div>

                    {/* Logout */}
                    <div className="border-t border-secondary-200 dark:border-secondary-700 py-1">
                      <button
                        onClick={() => {
                          setIsUserMenuOpen(false);
                          handleLogout();
                        }}
                        className="flex items-center gap-2 w-full px-4 py-2 text-sm text-danger-600 dark:text-danger-400 hover:bg-secondary-100 dark:hover:bg-secondary-700"
                      >
                        <FiLogOut className="w-4 h-4" />
                        Sign out
                      </button>
                    </div>
                  </motion.div>
                </>
              )}
            </AnimatePresence>
          </div>
        </div>
      </div>
    </header>
  );
};

export default Header;
