/**
 * IMDRS V2.0 Skills Service
 *
 * Handles all skill-related API calls:
 * - Skill CRUD operations
 * - Skill search and filtering
 * - User skill management
 * - Related skills lookup
 */

import apiClient from './client';
import type {
  Skill,
  SkillWithGap,
  SkillFilters,
  PaginatedResponse,
} from '@/types';

/**
 * Skills service for managing skill data.
 */
export const skillsService = {
  /**
   * Get paginated list of skills.
   */
  async getSkills(params?: {
    page?: number;
    limit?: number;
    filters?: SkillFilters;
  }): Promise<PaginatedResponse<Skill>> {
    const queryParams = new URLSearchParams();

    if (params?.page) queryParams.append('page', params.page.toString());
    if (params?.limit) queryParams.append('limit', params.limit.toString());

    // Add filters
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
   * Get single skill by ID.
   */
  async getSkillById(id: number): Promise<Skill> {
    const response = await apiClient.get(`/skills/${id}`);
    return response.data;
  },

  /**
   * Get skills with gap scores for an industry.
   */
  async getSkillsWithGap(industryId: number): Promise<SkillWithGap[]> {
    const response = await apiClient.get(
      `/analytics/gap-scores?industry_id=${industryId}`
    );
    return response.data;
  },

  /**
   * Get related skills for a skill.
   */
  async getRelatedSkills(skillId: number): Promise<Skill[]> {
    const response = await apiClient.get(`/skills/${skillId}/related`);
    return response.data;
  },

  /**
   * Get user's skills.
   */
  async getUserSkills(): Promise<Skill[]> {
    const response = await apiClient.get('/users/me/skills');
    return response.data;
  },

  /**
   * Add skill to user profile.
   */
  async addUserSkill(data: {
    skillId: number;
    proficiencyLevel: number;
  }): Promise<Skill> {
    const response = await apiClient.post('/users/me/skills', data);
    return response.data;
  },

  /**
   * Update user skill proficiency.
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
   * Remove skill from user profile.
   */
  async removeUserSkill(skillId: number): Promise<void> {
    await apiClient.delete(`/users/me/skills/${skillId}`);
  },

  /**
   * Search skills by query.
   */
  async searchSkills(query: string): Promise<Skill[]> {
    const response = await apiClient.get(`/search/skills?q=${encodeURIComponent(query)}`);
    return response.data;
  },

  /**
   * Get skill categories.
   */
  async getCategories(): Promise<{ value: string; label: string }[]> {
    const response = await apiClient.get('/skills/categories');
    return response.data;
  },

  /**
   * Get top skills by demand.
   */
  async getTopSkills(limit: number = 10): Promise<Skill[]> {
    const response = await apiClient.get(`/skills/top?limit=${limit}`);
    return response.data;
  },

  /**
   * Get emerging skills.
   */
  async getEmergingSkills(limit: number = 10): Promise<Skill[]> {
    const response = await apiClient.get(`/skills/emerging?limit=${limit}`);
    return response.data;
  },

  /**
   * Get skill hierarchy (for tree visualization).
   */
  async getSkillHierarchy(): Promise<any> {
    const response = await apiClient.get('/skills/hierarchy');
    return response.data;
  },
};

export default skillsService;
