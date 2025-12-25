/**
 * IMDRS V2.0 Alerts Redux Slice
 *
 * Manages alert notifications state including:
 * - Alert CRUD operations
 * - Alert triggers and conditions
 * - Notification preferences
 */

import { createSlice, createAsyncThunk, PayloadAction } from '@reduxjs/toolkit';
import { alertsService } from '@/services/api/alertsService';
import type { Alert, AlertCreate, AlertNotification } from '@/types';

// Alerts state interface
interface AlertsState {
  items: Alert[];
  notifications: AlertNotification[];
  unreadCount: number;
  isLoading: boolean;
  error: string | null;
}

// Initial state
const initialState: AlertsState = {
  items: [],
  notifications: [],
  unreadCount: 0,
  isLoading: false,
  error: null,
};

// Async thunks

/**
 * Fetch user's alerts.
 */
export const fetchAlerts = createAsyncThunk(
  'alerts/fetchAlerts',
  async (_, { rejectWithValue }) => {
    try {
      const alerts = await alertsService.getAlerts();
      return alerts;
    } catch (error: any) {
      return rejectWithValue(
        error.response?.data?.message || 'Failed to fetch alerts'
      );
    }
  }
);

/**
 * Create new alert.
 */
export const createAlert = createAsyncThunk(
  'alerts/createAlert',
  async (data: AlertCreate, { rejectWithValue }) => {
    try {
      const alert = await alertsService.createAlert(data);
      return alert;
    } catch (error: any) {
      return rejectWithValue(
        error.response?.data?.message || 'Failed to create alert'
      );
    }
  }
);

/**
 * Update alert.
 */
export const updateAlert = createAsyncThunk(
  'alerts/updateAlert',
  async (data: { id: string; updates: Partial<Alert> }, { rejectWithValue }) => {
    try {
      const alert = await alertsService.updateAlert(data.id, data.updates);
      return alert;
    } catch (error: any) {
      return rejectWithValue(
        error.response?.data?.message || 'Failed to update alert'
      );
    }
  }
);

/**
 * Delete alert.
 */
export const deleteAlert = createAsyncThunk(
  'alerts/deleteAlert',
  async (id: string, { rejectWithValue }) => {
    try {
      await alertsService.deleteAlert(id);
      return id;
    } catch (error: any) {
      return rejectWithValue(
        error.response?.data?.message || 'Failed to delete alert'
      );
    }
  }
);

/**
 * Toggle alert enabled/disabled.
 */
export const toggleAlert = createAsyncThunk(
  'alerts/toggleAlert',
  async (id: string, { rejectWithValue }) => {
    try {
      const alert = await alertsService.toggleAlert(id);
      return alert;
    } catch (error: any) {
      return rejectWithValue(
        error.response?.data?.message || 'Failed to toggle alert'
      );
    }
  }
);

/**
 * Fetch alert notifications.
 */
export const fetchNotifications = createAsyncThunk(
  'alerts/fetchNotifications',
  async (_, { rejectWithValue }) => {
    try {
      const notifications = await alertsService.getNotifications();
      return notifications;
    } catch (error: any) {
      return rejectWithValue(
        error.response?.data?.message || 'Failed to fetch notifications'
      );
    }
  }
);

/**
 * Mark notification as read.
 */
export const markNotificationRead = createAsyncThunk(
  'alerts/markNotificationRead',
  async (id: string, { rejectWithValue }) => {
    try {
      await alertsService.markNotificationRead(id);
      return id;
    } catch (error: any) {
      return rejectWithValue(
        error.response?.data?.message || 'Failed to mark notification as read'
      );
    }
  }
);

/**
 * Mark all notifications as read.
 */
export const markAllNotificationsRead = createAsyncThunk(
  'alerts/markAllNotificationsRead',
  async (_, { rejectWithValue }) => {
    try {
      await alertsService.markAllNotificationsRead();
      return true;
    } catch (error: any) {
      return rejectWithValue(
        error.response?.data?.message || 'Failed to mark all as read'
      );
    }
  }
);

// Alerts slice
const alertsSlice = createSlice({
  name: 'alerts',
  initialState,
  reducers: {
    // Add notification (for real-time updates)
    addNotification: (state, action: PayloadAction<AlertNotification>) => {
      state.notifications.unshift(action.payload);
      if (!action.payload.isRead) {
        state.unreadCount += 1;
      }
    },
    // Clear error
    clearError: (state) => {
      state.error = null;
    },
  },
  extraReducers: (builder) => {
    // Fetch alerts
    builder
      .addCase(fetchAlerts.pending, (state) => {
        state.isLoading = true;
        state.error = null;
      })
      .addCase(fetchAlerts.fulfilled, (state, action) => {
        state.isLoading = false;
        state.items = action.payload;
      })
      .addCase(fetchAlerts.rejected, (state, action) => {
        state.isLoading = false;
        state.error = action.payload as string;
      });

    // Create alert
    builder
      .addCase(createAlert.pending, (state) => {
        state.isLoading = true;
      })
      .addCase(createAlert.fulfilled, (state, action) => {
        state.isLoading = false;
        state.items.push(action.payload);
      })
      .addCase(createAlert.rejected, (state, action) => {
        state.isLoading = false;
        state.error = action.payload as string;
      });

    // Update alert
    builder
      .addCase(updateAlert.fulfilled, (state, action) => {
        const index = state.items.findIndex(
          (a) => a.id === action.payload.id
        );
        if (index !== -1) {
          state.items[index] = action.payload;
        }
      });

    // Delete alert
    builder
      .addCase(deleteAlert.fulfilled, (state, action) => {
        state.items = state.items.filter((a) => a.id !== action.payload);
      });

    // Toggle alert
    builder
      .addCase(toggleAlert.fulfilled, (state, action) => {
        const index = state.items.findIndex(
          (a) => a.id === action.payload.id
        );
        if (index !== -1) {
          state.items[index] = action.payload;
        }
      });

    // Fetch notifications
    builder
      .addCase(fetchNotifications.pending, (state) => {
        state.isLoading = true;
      })
      .addCase(fetchNotifications.fulfilled, (state, action) => {
        state.isLoading = false;
        state.notifications = action.payload;
        state.unreadCount = action.payload.filter(
          (n: AlertNotification) => !n.isRead
        ).length;
      })
      .addCase(fetchNotifications.rejected, (state, action) => {
        state.isLoading = false;
        state.error = action.payload as string;
      });

    // Mark notification read
    builder
      .addCase(markNotificationRead.fulfilled, (state, action) => {
        const notification = state.notifications.find(
          (n) => n.id === action.payload
        );
        if (notification && !notification.isRead) {
          notification.isRead = true;
          state.unreadCount = Math.max(0, state.unreadCount - 1);
        }
      });

    // Mark all notifications read
    builder
      .addCase(markAllNotificationsRead.fulfilled, (state) => {
        state.notifications.forEach((n) => {
          n.isRead = true;
        });
        state.unreadCount = 0;
      });
  },
});

export const { addNotification, clearError } = alertsSlice.actions;
export default alertsSlice.reducer;
