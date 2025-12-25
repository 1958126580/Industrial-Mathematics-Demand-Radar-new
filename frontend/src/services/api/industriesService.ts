/**
 * IMDRS V2.0 Industries Service
 *
 * Handles all industry-related API calls:
 * - Industry CRUD operations
 * - Industry statistics
 * - Industry-skill relationships
 */

import apiClient from './client';
import type {
  Industry,
  IndustryWithStats,
  IndustryFilters,
  PaginatedResponse,
} from '@/types';

/**
 * Industries service for managing industry data.
 */
export const industriesService = {
  /**
   * Get paginated list of industries.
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
   * Get single industry by ID with statistics.
   */
  async getIndustryById(id: number): Promise<IndustryWithStats> {
    const response = await apiClient.get(`/industries/${id}`);
    return response.data;
  },

  /**
   * Get top industries by demand.
   */
  async getTopIndustries(limit: number = 10): Promise<IndustryWithStats[]> {
    const response = await apiClient.get(`/industries/top?limit=${limit}`);
    return response.data;
  },

  /**
   * Get industries that demand a specific skill.
   */
  async getIndustriesForSkill(skillId: number): Promise<Industry[]> {
    const response = await apiClient.get(`/skills/${skillId}/industries`);
    return response.data;
  },

  /**
   * Get industry sectors list.
   */
  async getSectors(): Promise<{ value: string; label: string }[]> {
    const response = await apiClient.get('/industries/sectors');
    return response.data;
  },

  /**
   * Get skills demanded by an industry.
   */
  async getIndustrySkills(industryId: number): Promise<any[]> {
    const response = await apiClient.get(`/industries/${industryId}/skills`);
    return response.data;
  },

  /**
   * Get industry companies.
   */
  async getIndustryCompanies(industryId: number): Promise<any[]> {
    const response = await apiClient.get(`/industries/${industryId}/companies`);
    return response.data;
  },
};

export default industriesService;
