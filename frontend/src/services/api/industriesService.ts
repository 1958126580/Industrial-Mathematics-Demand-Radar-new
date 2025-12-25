/**
 * IMDRS V2.0 行业服务
 *
 * 处理所有与行业相关的 API 调用:
 * - 行业 CRUD 操作
 * - 行业统计数据
 * - 行业-技能关系
 */

import apiClient from './client';
import type {
  Industry,
  IndustryWithStats,
  IndustryFilters,
  PaginatedResponse,
} from '@/types';

/**
 * 行业服务，用于管理行业数据。
 */
export const industriesService = {
  /**
   * 获取分页的行业列表。
   */
  async getIndustries(params?: {
    page?: number;
    limit?: number;
    filters?: IndustryFilters;
  }): Promise<PaginatedResponse<Industry>> {
    const queryParams = new URLSearchParams();

    if (params?.page) queryParams.append('page', params.page.toString());
    if (params?.limit) queryParams.append('limit', params.limit.toString());

    if (params?.filters) {
      const { sector, search, hasGapAbove } = params.filters;

      if (sector) queryParams.append('sector', sector);
      if (search) queryParams.append('search', search);
      if (hasGapAbove !== undefined)
        queryParams.append('has_gap_above', hasGapAbove.toString());
    }

    const response = await apiClient.get(`/industries?${queryParams.toString()}`);
    return response.data;
  },

  /**
   * 根据 ID 获取单个行业及其统计数据。
   */
  async getIndustryById(id: number): Promise<IndustryWithStats> {
    const response = await apiClient.get(`/industries/${id}`);
    return response.data;
  },

  /**
   * 按需求获取热门行业。
   */
  async getTopIndustries(limit: number = 10): Promise<IndustryWithStats[]> {
    const response = await apiClient.get(`/industries/top?limit=${limit}`);
    return response.data;
  },

  /**
   * 获取需要特定技能的行业。
   */
  async getIndustriesForSkill(skillId: number): Promise<Industry[]> {
    const response = await apiClient.get(`/skills/${skillId}/industries`);
    return response.data;
  },

  /**
   * 获取行业部门列表。
   */
  async getSectors(): Promise<{ value: string; label: string }[]> {
    const response = await apiClient.get('/industries/sectors');
    return response.data;
  },

  /**
   * 获取某个行业需要的技能。
   */
  async getIndustrySkills(industryId: number): Promise<any[]> {
    const response = await apiClient.get(`/industries/${industryId}/skills`);
    return response.data;
  },

  /**
   * 获取行业内的公司。
   */
  async getIndustryCompanies(industryId: number): Promise<any[]> {
    const response = await apiClient.get(`/industries/${industryId}/companies`);
    return response.data;
  },
};

export default industriesService;
