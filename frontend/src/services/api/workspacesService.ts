/**
 * IMDRS V2.0 工作空间服务
 *
 * 处理所有与工作空间相关的 API 调用:
 * - 工作空间 CRUD 操作
 * - 成员管理
 * - 共享分析
 */

import apiClient from './client';
import type { Workspace, WorkspaceMember, SharedAnalysis } from '@/types';

/**
 * 工作空间服务，用于协作工作空间管理。
 */
export const workspacesService = {
  /**
   * 获取用户的工作空间。
   */
  async getWorkspaces(): Promise<Workspace[]> {
    const response = await apiClient.get('/workspaces');
    return response.data;
  },

  /**
   * 根据 ID 获取工作空间。
   */
  async getWorkspaceById(id: string): Promise<Workspace> {
    const response = await apiClient.get(`/workspaces/${id}`);
    return response.data;
  },

  /**
   * 创建新工作空间。
   */
  async createWorkspace(data: {
    name: string;
    description?: string;
  }): Promise<Workspace> {
    const response = await apiClient.post('/workspaces', data);
    return response.data;
  },

  /**
   * 更新工作空间。
   */
  async updateWorkspace(data: {
    id: string;
    name?: string;
    description?: string;
  }): Promise<Workspace> {
    const { id, ...updateData } = data;
    const response = await apiClient.put(`/workspaces/${id}`, updateData);
    return response.data;
  },

  /**
   * 删除工作空间。
   */
  async deleteWorkspace(id: string): Promise<void> {
    await apiClient.delete(`/workspaces/${id}`);
  },

  /**
   * 获取工作空间成员。
   */
  async getWorkspaceMembers(workspaceId: string): Promise<WorkspaceMember[]> {
    const response = await apiClient.get(`/workspaces/${workspaceId}/members`);
    return response.data;
  },

  /**
   * 将成员添加到工作空间。
   */
  async addMember(data: {
    workspaceId: string;
    email: string;
    role: string;
  }): Promise<WorkspaceMember> {
    const response = await apiClient.post(
      `/workspaces/${data.workspaceId}/members`,
      { email: data.email, role: data.role }
    );
    return response.data;
  },

  /**
   * 更新成员角色。
   */
  async updateMemberRole(data: {
    workspaceId: string;
    userId: string;
    role: string;
  }): Promise<WorkspaceMember> {
    const response = await apiClient.put(
      `/workspaces/${data.workspaceId}/members/${data.userId}`,
      { role: data.role }
    );
    return response.data;
  },

  /**
   * 从工作空间中移除成员。
   */
  async removeMember(data: {
    workspaceId: string;
    userId: string;
  }): Promise<void> {
    await apiClient.delete(
      `/workspaces/${data.workspaceId}/members/${data.userId}`
    );
  },

  /**
   * 在工作空间中共享分析。
   */
  async shareAnalysis(data: {
    workspaceId: string;
    title: string;
    type: string;
    data: any;
  }): Promise<SharedAnalysis> {
    const response = await apiClient.post(
      `/workspaces/${data.workspaceId}/analyses`,
      { title: data.title, type: data.type, data: data.data }
    );
    return response.data;
  },

  /**
   * 获取工作空间中的共享分析。
   */
  async getSharedAnalyses(workspaceId: string): Promise<SharedAnalysis[]> {
    const response = await apiClient.get(`/workspaces/${workspaceId}/analyses`);
    return response.data;
  },

  /**
   * 删除共享分析。
   */
  async deleteSharedAnalysis(
    workspaceId: string,
    analysisId: string
  ): Promise<void> {
    await apiClient.delete(
      `/workspaces/${workspaceId}/analyses/${analysisId}`
    );
  },
};

export default workspacesService;
