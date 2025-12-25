/**
 * IMDRS V2.0 分析服务
 *
 * 处理所有与分析相关的 API 调用:
 * - 缺口分数计算
 * - 预测
 * - 雷达图数据
 * - 趋势分析
 */

import apiClient from './client';
import type { GapScore, Forecast, RadarData, TrendData } from '@/types';

/**
 * 分析服务，用于缺口分数、预测和趋势。
 */
export const analyticsService = {
  /**
   * 获取行业中技能的缺口分数。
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
   * 获取技能-行业对的详细缺口分数。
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
   * 获取技能需求预测。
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
   * 获取雷达图数据。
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
   * 获取技能的趋势数据。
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
   * 获取多个实体的比较数据。
   */
  async getComparisonData(params: {
    type: 'skills' | 'industries';
    ids: number[];
  }): Promise<RadarData[]> {
    const response = await apiClient.post('/analytics/compare', params);
    return response.data;
  },

  /**
   * 获取全局雷达视图数据。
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
   * 获取仪表板统计数据。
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
