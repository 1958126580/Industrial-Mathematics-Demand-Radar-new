/**
 * IMDRS V2.0 认证服务
 *
 * 处理所有与认证相关的 API 调用:
 * - 登录/登出
 * - 注册
 * - 个人资料管理
 * - 密码重置
 */

import apiClient from './client';
import type {
  User,
  LoginCredentials,
  RegisterData,
  AuthResponse,
} from '@/types';

/**
 * 认证服务，用于用户登录、注册和个人资料管理。
 */
export const authService = {
  /**
   * 使用邮箱和密码登录用户。
   */
  async login(credentials: LoginCredentials): Promise<AuthResponse> {
    // OAuth2 期望 form-urlencoded 格式的数据
    const formData = new URLSearchParams();
    formData.append('username', credentials.email);
    formData.append('password', credentials.password);

    const response = await apiClient.post('/auth/login', formData, {
      headers: {
        'Content-Type': 'application/x-www-form-urlencoded',
      },
    });
    return response.data;
  },

  /**
   * 注册新用户。
   */
  async register(data: RegisterData): Promise<AuthResponse> {
    const response = await apiClient.post('/auth/register', data);
    return response.data;
  },

  /**
   * 获取当前已认证用户。
   */
  async getCurrentUser(): Promise<User> {
    const response = await apiClient.get('/users/me');
    return response.data;
  },

  /**
   * 更新用户个人资料。
   */
  async updateProfile(data: Partial<User>): Promise<User> {
    const response = await apiClient.put('/users/me', data);
    return response.data;
  },

  /**
   * 修改用户密码。
   */
  async changePassword(data: {
    currentPassword: string;
    newPassword: string;
  }): Promise<void> {
    await apiClient.post('/auth/change-password', data);
  },

  /**
   * 请求密码重置邮件。
   */
  async requestPasswordReset(email: string): Promise<void> {
    await apiClient.post('/auth/forgot-password', { email });
  },

  /**
   * 使用 token 重置密码。
   */
  async resetPassword(data: {
    token: string;
    newPassword: string;
  }): Promise<void> {
    await apiClient.post('/auth/reset-password', data);
  },

  /**
   * 刷新访问 token。
   */
  async refreshToken(refreshToken: string): Promise<AuthResponse> {
    const response = await apiClient.post('/auth/refresh', {
      refresh_token: refreshToken,
    });
    return response.data;
  },

  /**
   * 上传用户简历以提取技能。
   */
  async uploadResume(file: File): Promise<User> {
    const formData = new FormData();
    formData.append('file', file);

    const response = await apiClient.post('/users/me/resume', formData, {
      headers: {
        'Content-Type': 'multipart/form-data',
      },
    });
    return response.data;
  },
};

export default authService;
