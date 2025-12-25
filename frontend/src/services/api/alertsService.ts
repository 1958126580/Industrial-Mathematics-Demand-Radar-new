/**
 * IMDRS V2.0 Alerts Service
 *
 * Handles all alert-related API calls:
 * - Alert CRUD operations
 * - Notification management
 */

import apiClient from './client';
import type { Alert, AlertCreate, AlertNotification } from '@/types';

/**
 * Alerts service for managing user alerts and notifications.
 */
export const alertsService = {
  /**
   * Get user's alerts.
   */
  async getAlerts(): Promise<Alert[]> {
    const response = await apiClient.get('/alerts');
    return response.data;
  },

  /**
   * Create new alert.
   */
  async createAlert(data: AlertCreate): Promise<Alert> {
    const response = await apiClient.post('/alerts', data);
    return response.data;
  },

  /**
   * Update alert.
   */
  async updateAlert(id: string, updates: Partial<Alert>): Promise<Alert> {
    const response = await apiClient.put(`/alerts/${id}`, updates);
    return response.data;
  },

  /**
   * Delete alert.
   */
  async deleteAlert(id: string): Promise<void> {
    await apiClient.delete(`/alerts/${id}`);
  },

  /**
   * Toggle alert enabled/disabled.
   */
  async toggleAlert(id: string): Promise<Alert> {
    const response = await apiClient.post(`/alerts/${id}/toggle`);
    return response.data;
  },

  /**
   * Get alert notifications.
   */
  async getNotifications(): Promise<AlertNotification[]> {
    const response = await apiClient.get('/alerts/notifications');
    return response.data;
  },

  /**
   * Mark notification as read.
   */
  async markNotificationRead(id: string): Promise<void> {
    await apiClient.post(`/alerts/notifications/${id}/read`);
  },

  /**
   * Mark all notifications as read.
   */
  async markAllNotificationsRead(): Promise<void> {
    await apiClient.post('/alerts/notifications/read-all');
  },

  /**
   * Delete notification.
   */
  async deleteNotification(id: string): Promise<void> {
    await apiClient.delete(`/alerts/notifications/${id}`);
  },
};

export default alertsService;
