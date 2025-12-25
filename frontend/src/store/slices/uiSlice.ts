/**
 * IMDRS V2.0 UI Redux Slice
 *
 * Manages UI state including:
 * - Theme (dark/light mode)
 * - Sidebar visibility
 * - Modal states
 * - Toast notifications
 */

import { createSlice, PayloadAction } from '@reduxjs/toolkit';

// Theme type
type Theme = 'light' | 'dark' | 'system';

// Modal types
type ModalType =
  | 'skillDetail'
  | 'industryDetail'
  | 'addSkill'
  | 'createWorkspace'
  | 'createAlert'
  | 'confirmDelete'
  | null;

// UI state interface
interface UIState {
  theme: Theme;
  isSidebarOpen: boolean;
  isSidebarCollapsed: boolean;
  activeModal: ModalType;
  modalData: any;
  isSearchOpen: boolean;
  breadcrumbs: { label: string; path: string }[];
}

// Get initial theme from localStorage or system preference
const getInitialTheme = (): Theme => {
  const stored = localStorage.getItem('imdrs_theme') as Theme | null;
  if (stored) return stored;

  if (typeof window !== 'undefined') {
    return window.matchMedia('(prefers-color-scheme: dark)').matches
      ? 'dark'
      : 'light';
  }

  return 'light';
};

// Initial state
const initialState: UIState = {
  theme: getInitialTheme(),
  isSidebarOpen: true,
  isSidebarCollapsed: false,
  activeModal: null,
  modalData: null,
  isSearchOpen: false,
  breadcrumbs: [],
};

// UI slice
const uiSlice = createSlice({
  name: 'ui',
  initialState,
  reducers: {
    // Set theme
    setTheme: (state, action: PayloadAction<Theme>) => {
      state.theme = action.payload;
      localStorage.setItem('imdrs_theme', action.payload);

      // Apply theme to document
      if (action.payload === 'dark') {
        document.documentElement.classList.add('dark');
      } else if (action.payload === 'light') {
        document.documentElement.classList.remove('dark');
      } else {
        // System theme
        const isDark = window.matchMedia(
          '(prefers-color-scheme: dark)'
        ).matches;
        if (isDark) {
          document.documentElement.classList.add('dark');
        } else {
          document.documentElement.classList.remove('dark');
        }
      }
    },

    // Toggle theme between light and dark
    toggleTheme: (state) => {
      const newTheme = state.theme === 'dark' ? 'light' : 'dark';
      state.theme = newTheme;
      localStorage.setItem('imdrs_theme', newTheme);

      if (newTheme === 'dark') {
        document.documentElement.classList.add('dark');
      } else {
        document.documentElement.classList.remove('dark');
      }
    },

    // Toggle sidebar open/closed
    toggleSidebar: (state) => {
      state.isSidebarOpen = !state.isSidebarOpen;
    },

    // Set sidebar open state
    setSidebarOpen: (state, action: PayloadAction<boolean>) => {
      state.isSidebarOpen = action.payload;
    },

    // Toggle sidebar collapsed state
    toggleSidebarCollapse: (state) => {
      state.isSidebarCollapsed = !state.isSidebarCollapsed;
    },

    // Set sidebar collapsed state
    setSidebarCollapsed: (state, action: PayloadAction<boolean>) => {
      state.isSidebarCollapsed = action.payload;
    },

    // Open modal
    openModal: (
      state,
      action: PayloadAction<{ type: ModalType; data?: any }>
    ) => {
      state.activeModal = action.payload.type;
      state.modalData = action.payload.data || null;
    },

    // Close modal
    closeModal: (state) => {
      state.activeModal = null;
      state.modalData = null;
    },

    // Toggle search
    toggleSearch: (state) => {
      state.isSearchOpen = !state.isSearchOpen;
    },

    // Set search open state
    setSearchOpen: (state, action: PayloadAction<boolean>) => {
      state.isSearchOpen = action.payload;
    },

    // Set breadcrumbs
    setBreadcrumbs: (
      state,
      action: PayloadAction<{ label: string; path: string }[]>
    ) => {
      state.breadcrumbs = action.payload;
    },

    // Add breadcrumb
    addBreadcrumb: (
      state,
      action: PayloadAction<{ label: string; path: string }>
    ) => {
      state.breadcrumbs.push(action.payload);
    },

    // Clear breadcrumbs
    clearBreadcrumbs: (state) => {
      state.breadcrumbs = [];
    },
  },
});

export const {
  setTheme,
  toggleTheme,
  toggleSidebar,
  setSidebarOpen,
  toggleSidebarCollapse,
  setSidebarCollapsed,
  openModal,
  closeModal,
  toggleSearch,
  setSearchOpen,
  setBreadcrumbs,
  addBreadcrumb,
  clearBreadcrumbs,
} = uiSlice.actions;

export default uiSlice.reducer;
