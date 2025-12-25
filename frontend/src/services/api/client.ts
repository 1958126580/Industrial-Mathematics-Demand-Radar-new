/**
 * IMDRS V2.0 API Client 配置
 *
 * Axios 实例配置包括:
 * - 来自环境变量的基础 URL
 * - 请求/响应拦截器
 * - 认证 token 处理
 * - 错误处理
 */

import axios, { AxiosError, AxiosResponse } from 'axios';
import toast from 'react-hot-toast';

// 从环境变量获取 API 基础 URL
const API_BASE_URL = import.meta.env.VITE_API_URL || '/api/v1';

// 创建 axios 实例
const apiClient = axios.create({
  baseURL: API_BASE_URL,
  timeout: 30000,
  headers: {
    'Content-Type': 'application/json',
  },
});

// 请求拦截器，用于添加认证 token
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

// 响应拦截器，用于错误处理
apiClient.interceptors.response.use(
  (response: AxiosResponse) => {
    return response;
  },
  (error: AxiosError) => {
    // 处理特定错误情况
    if (error.response) {
      const status = error.response.status;
      const data = error.response.data as any;

      switch (status) {
        case 401:
          // 未授权 - 清除 token 并重定向到登录页
          localStorage.removeItem('imdrs_token');
          if (window.location.pathname !== '/login') {
            window.location.href = '/login';
          }
          break;

        case 403:
          // 禁止访问
          toast.error('您没有权限执行此操作');
          break;

        case 404:
          // 未找到
          toast.error(data?.message || '资源未找到');
          break;

        case 422:
          // 验证错误
          const validationMessage =
            data?.detail?.[0]?.msg || data?.message || '验证错误';
          toast.error(validationMessage);
          break;

        case 429:
          // 请求限流
          toast.error('请求过于频繁，请稍后再试');
          break;

        case 500:
        case 502:
        case 503:
          // 服务器错误
          toast.error('服务器错误，请稍后再试');
          break;

        default:
          // 通用错误
          toast.error(data?.message || '发生错误');
      }
    } else if (error.request) {
      // 网络错误
      toast.error('网络错误，请检查您的连接');
    }

    return Promise.reject(error);
  }
);

export default apiClient;
