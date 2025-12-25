/**
 * IMDRS V2.0 Workspaces Service
 *
 * Handles all workspace-related API calls:
 * - Workspace CRUD operations
 * - Member management
 * - Shared analyses
 */

import apiClient from './client';
import type { Workspace, WorkspaceMember, SharedAnalysis } from '@/types';

/**
 * Workspaces service for collaborative workspace management.
 */
export const workspacesService = {
  /**
   * Get user's workspaces.
   */
  async getWorkspaces(): Promise<Workspace[]> {
    const response = await apiClient.get('/workspaces');
    return response.data;
  },

  /**
   * Get workspace by ID.
   */
  async getWorkspaceById(id: string): Promise<Workspace> {
    const response = await apiClient.get(`/workspaces/${id}`);
    return response.data;
  },

  /**
   * Create new workspace.
   */
  async createWorkspace(data: {
    name: string;
    description?: string;
  }): Promise<Workspace> {
    const response = await apiClient.post('/workspaces', data);
    return response.data;
  },

  /**
   * Update workspace.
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
   * Delete workspace.
   */
  async deleteWorkspace(id: string): Promise<void> {
    await apiClient.delete(`/workspaces/${id}`);
  },

  /**
   * Get workspace members.
   */
  async getWorkspaceMembers(workspaceId: string): Promise<WorkspaceMember[]> {
    const response = await apiClient.get(`/workspaces/${workspaceId}/members`);
    return response.data;
  },

  /**
   * Add member to workspace.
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
   * Update member role.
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
   * Remove member from workspace.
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
   * Share analysis in workspace.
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
   * Get shared analyses in workspace.
   */
  async getSharedAnalyses(workspaceId: string): Promise<SharedAnalysis[]> {
    const response = await apiClient.get(`/workspaces/${workspaceId}/analyses`);
    return response.data;
  },

  /**
   * Delete shared analysis.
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
