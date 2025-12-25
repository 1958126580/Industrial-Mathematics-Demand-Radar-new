/**
 * IMDRS V2.0 提醒 Redux Slice
 *
 * 管理提醒通知状态，包括：
 * - 提醒 CRUD 操作
 * - 提醒触发器和条件
 * - 通知偏好设置
 */

import { createSlice, createAsyncThunk, PayloadAction } from '@reduxjs/toolkit';
import { alertsService } from '@/services/api/alertsService';
import type { Alert, AlertCreate, AlertNotification } from '@/types';

// Alerts state 接口
interface AlertsState {
  items: Alert[];
  notifications: AlertNotification[];
  unreadCount: number;
  isLoading: boolean;
  error: string | null;
}

// 初始状态
const initialState: AlertsState = {
  items: [],
  notifications: [],
  unreadCount: 0,
  isLoading: false,
  error: null,
};

// Async thunk

/**
 * 获取用户的提醒。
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
 * 创建新提醒。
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
 * 更新提醒。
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
 * 删除提醒。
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
 * 切换提醒启用/禁用状态。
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
 * 获取提醒通知。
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
 * 将通知标记为已读。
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
 * 将所有通知标记为已读。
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
    // 添加通知（用于实时更新）
    addNotification: (state, action: PayloadAction<AlertNotification>) => {
      state.notifications.unshift(action.payload);
      if (!action.payload.isRead) {
        state.unreadCount += 1;
      }
    },
    // 清除错误
    clearError: (state) => {
      state.error = null;
    },
  },
  extraReducers: (builder) => {
    // 获取提醒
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

    // 创建提醒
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

    // 更新提醒
    builder
      .addCase(updateAlert.fulfilled, (state, action) => {
        const index = state.items.findIndex(
          (a) => a.id === action.payload.id
        );
        if (index !== -1) {
          state.items[index] = action.payload;
        }
      });

    // 删除提醒
    builder
      .addCase(deleteAlert.fulfilled, (state, action) => {
        state.items = state.items.filter((a) => a.id !== action.payload);
      });

    // 切换提醒
    builder
      .addCase(toggleAlert.fulfilled, (state, action) => {
        const index = state.items.findIndex(
          (a) => a.id === action.payload.id
        );
        if (index !== -1) {
          state.items[index] = action.payload;
        }
      });

    // 获取通知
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

    // 标记通知为已读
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

    // 标记所有通知为已读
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
