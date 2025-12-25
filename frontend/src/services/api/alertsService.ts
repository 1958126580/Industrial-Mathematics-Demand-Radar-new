/**
 * IMDRS V2.0 警报服务
 *
 * 处理所有与警报相关的 API 调用:
 * - 警报 CRUD 操作
 * - 通知管理
 */

import apiClient from './client';
import type { Alert, AlertCreate, AlertNotification } from '@/types';

/**
 * 警报服务，用于管理用户警报和通知。
 */
export const alertsService = {
  /**
   * 获取用户的警报。
   */
  async getAlerts(): Promise<Alert[]> {
    const response = await apiClient.get('/alerts');
    return response.data;
  },

  /**
   * 创建新警报。
   */
  async createAlert(data: AlertCreate): Promise<Alert> {
    const response = await apiClient.post('/alerts', data);
    return response.data;
  },

  /**
   * 更新警报。
   */
  async updateAlert(id: string, updates: Partial<Alert>): Promise<Alert> {
    const response = await apiClient.put(`/alerts/${id}`, updates);
    return response.data;
  },

  /**
   * 删除警报。
   */
  async deleteAlert(id: string): Promise<void> {
    await apiClient.delete(`/alerts/${id}`);
  },

  /**
   * 切换警报启用/禁用状态。
   */
  async toggleAlert(id: string): Promise<Alert> {
    const response = await apiClient.post(`/alerts/${id}/toggle`);
    return response.data;
  },

  /**
   * 获取警报通知。
   */
  async getNotifications(): Promise<AlertNotification[]> {
    const response = await apiClient.get('/alerts/notifications');
    return response.data;
  },

  /**
   * 将通知标记为已读。
   */
  async markNotificationRead(id: string): Promise<void> {
    await apiClient.post(`/alerts/notifications/${id}/read`);
  },

  /**
   * 将所有通知标记为已读。
   */
  async markAllNotificationsRead(): Promise<void> {
    await apiClient.post('/alerts/notifications/read-all');
  },

  /**
   * 删除通知。
   */
  async deleteNotification(id: string): Promise<void> {
    await apiClient.delete(`/alerts/notifications/${id}`);
  },
};

export default alertsService;
