/**
 * IMDRS V2.0 Authentication Service
 *
 * Handles all authentication-related API calls:
 * - Login/Logout
 * - Registration
 * - Profile management
 * - Password reset
 */

import apiClient from './client';
import type {
  User,
  LoginCredentials,
  RegisterData,
  AuthResponse,
} from '@/types';

/**
 * Authentication service for user login, registration, and profile management.
 */
export const authService = {
  /**
   * Login user with email and password.
   */
  async login(credentials: LoginCredentials): Promise<AuthResponse> {
    // OAuth2 expects form-urlencoded data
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
   * Register a new user.
   */
  async register(data: RegisterData): Promise<AuthResponse> {
    const response = await apiClient.post('/auth/register', data);
    return response.data;
  },

  /**
   * Get current authenticated user.
   */
  async getCurrentUser(): Promise<User> {
    const response = await apiClient.get('/users/me');
    return response.data;
  },

  /**
   * Update user profile.
   */
  async updateProfile(data: Partial<User>): Promise<User> {
    const response = await apiClient.put('/users/me', data);
    return response.data;
  },

  /**
   * Change user password.
   */
  async changePassword(data: {
    currentPassword: string;
    newPassword: string;
  }): Promise<void> {
    await apiClient.post('/auth/change-password', data);
  },

  /**
   * Request password reset email.
   */
  async requestPasswordReset(email: string): Promise<void> {
    await apiClient.post('/auth/forgot-password', { email });
  },

  /**
   * Reset password with token.
   */
  async resetPassword(data: {
    token: string;
    newPassword: string;
  }): Promise<void> {
    await apiClient.post('/auth/reset-password', data);
  },

  /**
   * Refresh access token.
   */
  async refreshToken(refreshToken: string): Promise<AuthResponse> {
    const response = await apiClient.post('/auth/refresh', {
      refresh_token: refreshToken,
    });
    return response.data;
  },

  /**
   * Upload user resume for skill extraction.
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
