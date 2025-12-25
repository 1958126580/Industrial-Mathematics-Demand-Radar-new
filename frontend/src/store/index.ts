/**
 * IMDRS V2.0 Redux Store 配置
 *
 * 配置 Redux store，包含：
 * - 多个功能 slice
 * - Redux Toolkit middleware
 * - DevTools 集成
 * - 类型安全的 dispatch 和 selector
 */

import { configureStore, combineReducers } from '@reduxjs/toolkit';

import authReducer from './slices/authSlice';
import skillsReducer from './slices/skillsSlice';
import industriesReducer from './slices/industriesSlice';
import analyticsReducer from './slices/analyticsSlice';
import uiReducer from './slices/uiSlice';
import workspacesReducer from './slices/workspacesSlice';
import alertsReducer from './slices/alertsSlice';

// 合并所有 reducer
const rootReducer = combineReducers({
  auth: authReducer,
  skills: skillsReducer,
  industries: industriesReducer,
  analytics: analyticsReducer,
  ui: uiReducer,
  workspaces: workspacesReducer,
  alerts: alertsReducer,
});

// 配置 store
export const store = configureStore({
  reducer: rootReducer,
  middleware: (getDefaultMiddleware) =>
    getDefaultMiddleware({
      serializableCheck: {
        // 忽略特定路径中的非序列化值
        ignoredActions: ['auth/setUser', 'analytics/setForecast'],
        ignoredPaths: ['analytics.forecast.dates'],
      },
    }),
  devTools: process.env.NODE_ENV !== 'production',
});

// 导出 TypeScript 类型
export type RootState = ReturnType<typeof store.getState>;
export type AppDispatch = typeof store.dispatch;
