/**
 * IMDRS V2.0 Redux Store Configuration
 *
 * Configures the Redux store with:
 * - Multiple feature slices
 * - Redux Toolkit middleware
 * - DevTools integration
 * - Type-safe dispatch and selectors
 */

import { configureStore, combineReducers } from '@reduxjs/toolkit';

import authReducer from './slices/authSlice';
import skillsReducer from './slices/skillsSlice';
import industriesReducer from './slices/industriesSlice';
import analyticsReducer from './slices/analyticsSlice';
import uiReducer from './slices/uiSlice';
import workspacesReducer from './slices/workspacesSlice';
import alertsReducer from './slices/alertsSlice';

// Combine all reducers
const rootReducer = combineReducers({
  auth: authReducer,
  skills: skillsReducer,
  industries: industriesReducer,
  analytics: analyticsReducer,
  ui: uiReducer,
  workspaces: workspacesReducer,
  alerts: alertsReducer,
});

// Configure the store
export const store = configureStore({
  reducer: rootReducer,
  middleware: (getDefaultMiddleware) =>
    getDefaultMiddleware({
      serializableCheck: {
        // Ignore non-serializable values in specific paths
        ignoredActions: ['auth/setUser', 'analytics/setForecast'],
        ignoredPaths: ['analytics.forecast.dates'],
      },
    }),
  devTools: process.env.NODE_ENV !== 'production',
});

// Export types for TypeScript
export type RootState = ReturnType<typeof store.getState>;
export type AppDispatch = typeof store.dispatch;
