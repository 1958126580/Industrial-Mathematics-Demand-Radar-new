/**
 * IMDRS V2.0 UI Redux Slice
 *
 * 管理 UI 状态，包括：
 * - 主题（暗色/亮色模式）
 * - 侧边栏可见性
 * - Modal 状态
 * - Toast 通知
 */

import { createSlice, PayloadAction } from '@reduxjs/toolkit';

// Theme 类型
type Theme = 'light' | 'dark' | 'system';

// Modal 类型
type ModalType =
  | 'skillDetail'
  | 'industryDetail'
  | 'addSkill'
  | 'createWorkspace'
  | 'createAlert'
  | 'confirmDelete'
  | null;

// UI state 接口
interface UIState {
  theme: Theme;
  isSidebarOpen: boolean;
  isSidebarCollapsed: boolean;
  activeModal: ModalType;
  modalData: any;
  isSearchOpen: boolean;
  breadcrumbs: { label: string; path: string }[];
}

// 从 localStorage 或系统偏好获取初始主题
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

// 初始状态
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
    // 设置主题
    setTheme: (state, action: PayloadAction<Theme>) => {
      state.theme = action.payload;
      localStorage.setItem('imdrs_theme', action.payload);

      // 应用主题到文档
      if (action.payload === 'dark') {
        document.documentElement.classList.add('dark');
      } else if (action.payload === 'light') {
        document.documentElement.classList.remove('dark');
      } else {
        // 系统主题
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

    // 在亮色和暗色主题之间切换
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

    // 切换侧边栏打开/关闭
    toggleSidebar: (state) => {
      state.isSidebarOpen = !state.isSidebarOpen;
    },

    // 设置侧边栏打开状态
    setSidebarOpen: (state, action: PayloadAction<boolean>) => {
      state.isSidebarOpen = action.payload;
    },

    // 切换侧边栏折叠状态
    toggleSidebarCollapse: (state) => {
      state.isSidebarCollapsed = !state.isSidebarCollapsed;
    },

    // 设置侧边栏折叠状态
    setSidebarCollapsed: (state, action: PayloadAction<boolean>) => {
      state.isSidebarCollapsed = action.payload;
    },

    // 打开 modal
    openModal: (
      state,
      action: PayloadAction<{ type: ModalType; data?: any }>
    ) => {
      state.activeModal = action.payload.type;
      state.modalData = action.payload.data || null;
    },

    // 关闭 modal
    closeModal: (state) => {
      state.activeModal = null;
      state.modalData = null;
    },

    // 切换搜索
    toggleSearch: (state) => {
      state.isSearchOpen = !state.isSearchOpen;
    },

    // 设置搜索打开状态
    setSearchOpen: (state, action: PayloadAction<boolean>) => {
      state.isSearchOpen = action.payload;
    },

    // 设置面包屑
    setBreadcrumbs: (
      state,
      action: PayloadAction<{ label: string; path: string }[]>
    ) => {
      state.breadcrumbs = action.payload;
    },

    // 添加面包屑
    addBreadcrumb: (
      state,
      action: PayloadAction<{ label: string; path: string }>
    ) => {
      state.breadcrumbs.push(action.payload);
    },

    // 清除面包屑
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
