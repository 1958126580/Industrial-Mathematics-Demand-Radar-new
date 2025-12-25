/**
 * IMDRS V2.0 API Client Configuration
 *
 * Axios instance configured with:
 * - Base URL from environment
 * - Request/response interceptors
 * - Authentication token handling
 * - Error handling
 */

import axios, { AxiosError, AxiosResponse } from 'axios';
import toast from 'react-hot-toast';

// API base URL from environment
const API_BASE_URL = import.meta.env.VITE_API_URL || '/api/v1';

// Create axios instance
const apiClient = axios.create({
  baseURL: API_BASE_URL,
  timeout: 30000,
  headers: {
    'Content-Type': 'application/json',
  },
});

// Request interceptor to add auth token
apiClient.interceptors.request.use(
  (config) => {
    const token = localStorage.getItem('imdrs_token');
    if (token) {
      config.headers.Authorization = `Bearer ${token}`;
    }
    return config;
  },
  (error) => {
    return Promise.reject(error);
  }
);

// Response interceptor for error handling
apiClient.interceptors.response.use(
  (response: AxiosResponse) => {
    return response;
  },
  (error: AxiosError) => {
    // Handle specific error cases
    if (error.response) {
      const status = error.response.status;
      const data = error.response.data as any;

      switch (status) {
        case 401:
          // Unauthorized - clear token and redirect to login
          localStorage.removeItem('imdrs_token');
          if (window.location.pathname !== '/login') {
            window.location.href = '/login';
          }
          break;

        case 403:
          // Forbidden
          toast.error('You do not have permission to perform this action');
          break;

        case 404:
          // Not found
          toast.error(data?.message || 'Resource not found');
          break;

        case 422:
          // Validation error
          const validationMessage =
            data?.detail?.[0]?.msg || data?.message || 'Validation error';
          toast.error(validationMessage);
          break;

        case 429:
          // Rate limited
          toast.error('Too many requests. Please try again later.');
          break;

        case 500:
        case 502:
        case 503:
          // Server error
          toast.error('Server error. Please try again later.');
          break;

        default:
          // Generic error
          toast.error(data?.message || 'An error occurred');
      }
    } else if (error.request) {
      // Network error
      toast.error('Network error. Please check your connection.');
    }

    return Promise.reject(error);
  }
);

export default apiClient;
