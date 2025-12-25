/**
 * IMDRS V2.0 Analytics Service
 *
 * Handles all analytics-related API calls:
 * - Gap score calculations
 * - Forecasting
 * - Radar chart data
 * - Trend analysis
 */

import apiClient from './client';
import type { GapScore, Forecast, RadarData, TrendData } from '@/types';

/**
 * Analytics service for gap scores, forecasts, and trends.
 */
export const analyticsService = {
  /**
   * Get gap scores for skills in an industry.
   */
  async getGapScores(params: {
    industryId?: number;
    skillIds?: number[];
  }): Promise<GapScore[]> {
    const queryParams = new URLSearchParams();

    if (params.industryId)
      queryParams.append('industry_id', params.industryId.toString());
    if (params.skillIds?.length)
      queryParams.append('skill_ids', params.skillIds.join(','));

    const response = await apiClient.get(
      `/analytics/gap-scores?${queryParams.toString()}`
    );
    return response.data;
  },

  /**
   * Get detailed gap score for skill-industry pair.
   */
  async getGapScoreDetail(params: {
    skillId: number;
    industryId: number;
  }): Promise<GapScore> {
    const response = await apiClient.get(
      `/analytics/gap-scores/${params.skillId}/${params.industryId}`
    );
    return response.data;
  },

  /**
   * Get skill demand forecast.
   */
  async getForecast(params: {
    skillId: number;
    industryId?: number;
    horizonDays?: number;
  }): Promise<Forecast> {
    const queryParams = new URLSearchParams();
    queryParams.append('skill_id', params.skillId.toString());

    if (params.industryId)
      queryParams.append('industry_id', params.industryId.toString());
    if (params.horizonDays)
      queryParams.append('horizon_days', params.horizonDays.toString());

    const response = await apiClient.get(
      `/analytics/forecast?${queryParams.toString()}`
    );
    return response.data;
  },

  /**
   * Get radar chart data.
   */
  async getRadarData(params: {
    industryId?: number;
    skillIds?: number[];
  }): Promise<RadarData> {
    const queryParams = new URLSearchParams();

    if (params.industryId)
      queryParams.append('industry_id', params.industryId.toString());
    if (params.skillIds?.length)
      queryParams.append('skill_ids', params.skillIds.join(','));

    const response = await apiClient.get(
      `/analytics/radar?${queryParams.toString()}`
    );
    return response.data;
  },

  /**
   * Get trend data for skills.
   */
  async getTrends(params: {
    skillIds: number[];
    period?: string;
  }): Promise<TrendData[]> {
    const queryParams = new URLSearchParams();
    queryParams.append('skill_ids', params.skillIds.join(','));

    if (params.period) queryParams.append('period', params.period);

    const response = await apiClient.get(
      `/analytics/trends?${queryParams.toString()}`
    );
    return response.data;
  },

  /**
   * Get comparison data for multiple entities.
   */
  async getComparisonData(params: {
    type: 'skills' | 'industries';
    ids: number[];
  }): Promise<RadarData[]> {
    const response = await apiClient.post('/analytics/compare', params);
    return response.data;
  },

  /**
   * Get global radar view data.
   */
  async getGlobalRadarView(params?: {
    industryId?: number;
    topN?: number;
  }): Promise<RadarData> {
    const queryParams = new URLSearchParams();

    if (params?.industryId)
      queryParams.append('industry_id', params.industryId.toString());
    if (params?.topN) queryParams.append('top_n', params.topN.toString());

    const response = await apiClient.get(
      `/analytics/radar/global?${queryParams.toString()}`
    );
    return response.data;
  },

  /**
   * Get dashboard statistics.
   */
  async getDashboardStats(): Promise<{
    totalSkills: number;
    totalIndustries: number;
    avgGapScore: number;
    trendingSkills: number;
    userSkillsGap: number;
  }> {
    const response = await apiClient.get('/analytics/dashboard/stats');
    return response.data;
  },
};

export default analyticsService;
