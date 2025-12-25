/**
 * IMDRS V2.0 技能服务
 *
 * 处理所有与技能相关的 API 调用:
 * - 技能 CRUD 操作
 * - 技能搜索和过滤
 * - 用户技能管理
 * - 相关技能查询
 */

import apiClient from './client';
import type {
  Skill,
  SkillWithGap,
  SkillFilters,
  PaginatedResponse,
} from '@/types';

/**
 * 技能服务，用于管理技能数据。
 */
export const skillsService = {
  /**
   * 获取分页的技能列表。
   */
  async getSkills(params?: {
    page?: number;
    limit?: number;
    filters?: SkillFilters;
  }): Promise<PaginatedResponse<Skill>> {
    const queryParams = new URLSearchParams();

    if (params?.page) queryParams.append('page', params.page.toString());
    if (params?.limit) queryParams.append('limit', params.limit.toString());

    // 添加过滤条件
    if (params?.filters) {
      const { category, search, minDemand, maxDemand, trendDirection, industryId } =
        params.filters;

      if (category) queryParams.append('category', category);
      if (search) queryParams.append('search', search);
      if (minDemand !== undefined)
        queryParams.append('min_demand', minDemand.toString());
      if (maxDemand !== undefined)
        queryParams.append('max_demand', maxDemand.toString());
      if (trendDirection) queryParams.append('trend', trendDirection);
      if (industryId) queryParams.append('industry_id', industryId.toString());
    }

    const response = await apiClient.get(`/skills?${queryParams.toString()}`);
    return response.data;
  },

  /**
   * 根据 ID 获取单个技能。
   */
  async getSkillById(id: number): Promise<Skill> {
    const response = await apiClient.get(`/skills/${id}`);
    return response.data;
  },

  /**
   * 获取某个行业的技能及其缺口分数。
   */
  async getSkillsWithGap(industryId: number): Promise<SkillWithGap[]> {
    const response = await apiClient.get(
      `/analytics/gap-scores?industry_id=${industryId}`
    );
    return response.data;
  },

  /**
   * 获取某个技能的相关技能。
   */
  async getRelatedSkills(skillId: number): Promise<Skill[]> {
    const response = await apiClient.get(`/skills/${skillId}/related`);
    return response.data;
  },

  /**
   * 获取用户的技能。
   */
  async getUserSkills(): Promise<Skill[]> {
    const response = await apiClient.get('/users/me/skills');
    return response.data;
  },

  /**
   * 将技能添加到用户资料。
   */
  async addUserSkill(data: {
    skillId: number;
    proficiencyLevel: number;
  }): Promise<Skill> {
    const response = await apiClient.post('/users/me/skills', data);
    return response.data;
  },

  /**
   * 更新用户技能熟练度。
   */
  async updateUserSkill(
    skillId: number,
    proficiencyLevel: number
  ): Promise<Skill> {
    const response = await apiClient.put(`/users/me/skills/${skillId}`, {
      proficiency_level: proficiencyLevel,
    });
    return response.data;
  },

  /**
   * 从用户资料中移除技能。
   */
  async removeUserSkill(skillId: number): Promise<void> {
    await apiClient.delete(`/users/me/skills/${skillId}`);
  },

  /**
   * 根据查询搜索技能。
   */
  async searchSkills(query: string): Promise<Skill[]> {
    const response = await apiClient.get(`/search/skills?q=${encodeURIComponent(query)}`);
    return response.data;
  },

  /**
   * 获取技能分类。
   */
  async getCategories(): Promise<{ value: string; label: string }[]> {
    const response = await apiClient.get('/skills/categories');
    return response.data;
  },

  /**
   * 按需求获取热门技能。
   */
  async getTopSkills(limit: number = 10): Promise<Skill[]> {
    const response = await apiClient.get(`/skills/top?limit=${limit}`);
    return response.data;
  },

  /**
   * 获取新兴技能。
   */
  async getEmergingSkills(limit: number = 10): Promise<Skill[]> {
    const response = await apiClient.get(`/skills/emerging?limit=${limit}`);
    return response.data;
  },

  /**
   * 获取技能层次结构（用于树形可视化）。
   */
  async getSkillHierarchy(): Promise<any> {
    const response = await apiClient.get('/skills/hierarchy');
    return response.data;
  },
};

export default skillsService;
