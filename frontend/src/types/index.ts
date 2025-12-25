/**
 * IMDRS V2.0 TypeScript 类型定义
 *
 * 前端应用程序的中心类型定义。
 * 镜像后端 API schema 以确保类型安全。
 */

// ============================================================================
// 用户类型
// ============================================================================

export interface User {
  id: string;
  email: string;
  fullName: string;
  role: UserRole;
  avatarUrl?: string;
  title?: string;
  organization?: string;
  skills?: UserSkill[];
  createdAt: string;
  updatedAt: string;
}

export type UserRole = 'admin' | 'analyst' | 'viewer';

export interface UserSkill {
  skillId: number;
  skillName: string;
  proficiencyLevel: number;
  addedAt: string;
}

export interface LoginCredentials {
  email: string;
  password: string;
}

export interface RegisterData {
  email: string;
  password: string;
  fullName: string;
  title?: string;
  organization?: string;
}

export interface AuthResponse {
  access_token: string;
  token_type: string;
  user: User;
}

// ============================================================================
// 技能类型
// ============================================================================

export interface Skill {
  id: number;
  name: string;
  category: SkillCategory;
  description?: string;
  aliases?: string[];
  parentId?: number;
  demandScore?: number;
  trendDirection?: TrendDirection;
  createdAt: string;
  updatedAt: string;
}

export type SkillCategory =
  | 'core_mathematics'
  | 'applied_mathematics'
  | 'statistics'
  | 'machine_learning'
  | 'data_science'
  | 'programming'
  | 'domain_specific';

export type TrendDirection = 'rising' | 'declining' | 'stable' | 'volatile';

export interface SkillWithGap extends Skill {
  gapScore: number;
  demandLevel: number;
  supplyLevel: number;
  gapCategory: GapCategory;
}

export type GapCategory = 'critical' | 'high' | 'moderate' | 'low' | 'surplus';

export interface SkillFilters {
  category?: SkillCategory;
  search?: string;
  minDemand?: number;
  maxDemand?: number;
  trendDirection?: TrendDirection;
  industryId?: number;
}

// ============================================================================
// 行业类型
// ============================================================================

export interface Industry {
  id: number;
  name: string;
  sector: IndustrySector;
  description?: string;
  parentId?: number;
  skillCount?: number;
  avgGapScore?: number;
  createdAt: string;
  updatedAt: string;
}

export type IndustrySector =
  | 'technology'
  | 'finance'
  | 'healthcare'
  | 'manufacturing'
  | 'energy'
  | 'consulting'
  | 'retail'
  | 'aerospace'
  | 'automotive'
  | 'other';

export interface IndustryWithStats extends Industry {
  topSkills: SkillWithGap[];
  emergingSkills: Skill[];
  decliningSkills: Skill[];
  demandTrend: TrendData;
}

export interface IndustryFilters {
  sector?: IndustrySector;
  search?: string;
  hasGapAbove?: number;
}

// ============================================================================
// 分析类型
// ============================================================================

export interface GapScore {
  skillId: number;
  skillName: string;
  industryId: number;
  industryName: string;
  gapScore: number;
  demandLevel: number;
  supplyLevel: number;
  gapCategory: GapCategory;
  components: {
    jobPostingDemand: number;
    academicSupply: number;
    industryGrowth: number;
    skillComplexity: number;
  };
  confidence: number;
  calculatedAt: string;
}

export interface Forecast {
  skillId: number;
  skillName: string;
  industryId?: number;
  modelUsed: string;
  historicalData: ForecastPoint[];
  forecastData: ForecastPoint[];
  metrics: {
    mape?: number;
    rmse?: number;
    r2?: number;
  };
  generatedAt: string;
}

export interface ForecastPoint {
  date: string;
  value: number;
  lowerBound: number;
  upperBound: number;
  confidenceLevel: number;
}

export interface RadarData {
  id: number;
  name: string;
  type: 'skill' | 'industry';
  dimensions: RadarDimension[];
}

export interface RadarDimension {
  axis: string;
  value: number;
  maxValue: number;
}

export interface TrendData {
  entityId: number;
  entityName: string;
  entityType: 'skill' | 'industry';
  direction: TrendDirection;
  strength: 'weak' | 'moderate' | 'strong' | 'very_strong';
  currentValue: number;
  changePercent: number;
  dataPoints: {
    date: string;
    value: number;
  }[];
}

export interface AnalyticsFilters {
  industryId?: number;
  skillIds?: number[];
  period?: 'week' | 'month' | 'quarter' | 'year';
  startDate?: string;
  endDate?: string;
}

// ============================================================================
// 推荐类型
// ============================================================================

export interface Recommendation {
  id: string;
  type: RecommendationType;
  title: string;
  description: string;
  priority: 'high' | 'medium' | 'low';
  skillId?: number;
  industryId?: number;
  reasoning: string;
  confidence: number;
  actionItems?: string[];
  createdAt: string;
}

export type RecommendationType =
  | 'skill_gap'
  | 'emerging_skill'
  | 'industry_trend'
  | 'career_path'
  | 'learning_resource';

// ============================================================================
// 工作空间类型
// ============================================================================

export interface Workspace {
  id: string;
  name: string;
  description?: string;
  ownerId: string;
  memberCount: number;
  createdAt: string;
  updatedAt: string;
}

export interface WorkspaceMember {
  userId: string;
  email: string;
  fullName: string;
  role: 'owner' | 'editor' | 'viewer';
  joinedAt: string;
}

export interface SharedAnalysis {
  id: string;
  workspaceId: string;
  title: string;
  type: 'radar' | 'comparison' | 'forecast' | 'gap_analysis';
  data: any;
  createdBy: string;
  createdByName: string;
  createdAt: string;
  updatedAt: string;
}

// ============================================================================
// 提醒类型
// ============================================================================

export interface Alert {
  id: string;
  name: string;
  type: AlertType;
  condition: AlertCondition;
  isEnabled: boolean;
  lastTriggered?: string;
  createdAt: string;
  updatedAt: string;
}

export type AlertType =
  | 'skill_demand_change'
  | 'gap_score_threshold'
  | 'new_trend'
  | 'industry_update';

export interface AlertCondition {
  skillId?: number;
  industryId?: number;
  operator: 'gt' | 'lt' | 'eq' | 'gte' | 'lte' | 'change';
  value: number;
  period?: string;
}

export interface AlertCreate {
  name: string;
  type: AlertType;
  condition: AlertCondition;
}

export interface AlertNotification {
  id: string;
  alertId: string;
  alertName: string;
  message: string;
  isRead: boolean;
  data?: any;
  triggeredAt: string;
}

// ============================================================================
// 文档类型
// ============================================================================

export interface Document {
  id: string;
  title: string;
  type: DocumentType;
  sourceUrl?: string;
  content?: string;
  extractedSkills: string[];
  industries: string[];
  processedAt: string;
  createdAt: string;
}

export type DocumentType =
  | 'job_posting'
  | 'academic_paper'
  | 'patent'
  | 'news_article'
  | 'user_resume';

// ============================================================================
// 通用类型
// ============================================================================

export interface PaginatedResponse<T> {
  items: T[];
  page: number;
  limit: number;
  total: number;
  totalPages: number;
}

export interface ApiError {
  message: string;
  code?: string;
  details?: Record<string, any>;
}

export interface SelectOption {
  value: string | number;
  label: string;
}

// ============================================================================
// 图表类型
// ============================================================================

export interface ChartDataPoint {
  x: string | number;
  y: number;
  label?: string;
}

export interface RadarChartData {
  name: string;
  color: string;
  data: { axis: string; value: number }[];
}

export interface LineChartData {
  id: string;
  name: string;
  color: string;
  data: ChartDataPoint[];
}
