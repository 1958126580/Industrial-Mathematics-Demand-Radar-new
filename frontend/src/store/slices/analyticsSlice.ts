/**
 * IMDRS V2.0 分析 Redux Slice
 *
 * 管理分析数据状态，包括：
 * - 差距分数
 * - 预测
 * - 雷达图数据
 * - 趋势分析
 */

import { createSlice, createAsyncThunk, PayloadAction } from '@reduxjs/toolkit';
import { analyticsService } from '@/services/api/analyticsService';
import type {
  GapScore,
  Forecast,
  RadarData,
  TrendData,
  AnalyticsFilters,
} from '@/types';

// Analytics state 接口
interface AnalyticsState {
  gapScores: GapScore[];
  selectedGapScore: GapScore | null;
  forecast: Forecast | null;
  radarData: RadarData | null;
  trends: TrendData[];
  comparisonData: {
    skills: RadarData[];
    industries: RadarData[];
  };
  filters: AnalyticsFilters;
  isLoading: boolean;
  isForecastLoading: boolean;
  error: string | null;
}

// 初始状态
const initialState: AnalyticsState = {
  gapScores: [],
  selectedGapScore: null,
  forecast: null,
  radarData: null,
  trends: [],
  comparisonData: {
    skills: [],
    industries: [],
  },
  filters: {},
  isLoading: false,
  isForecastLoading: false,
  error: null,
};

// Async thunk

/**
 * 获取某个行业中技能的差距分数。
 */
export const fetchGapScores = createAsyncThunk(
  'analytics/fetchGapScores',
  async (
    params: { industryId?: number; skillIds?: number[] },
    { rejectWithValue }
  ) => {
    try {
      const scores = await analyticsService.getGapScores(params);
      return scores;
    } catch (error: any) {
      return rejectWithValue(
        error.response?.data?.message || 'Failed to fetch gap scores'
      );
    }
  }
);

/**
 * 获取特定技能-行业对的差距分数详情。
 */
export const fetchGapScoreDetail = createAsyncThunk(
  'analytics/fetchGapScoreDetail',
  async (
    params: { skillId: number; industryId: number },
    { rejectWithValue }
  ) => {
    try {
      const score = await analyticsService.getGapScoreDetail(params);
      return score;
    } catch (error: any) {
      return rejectWithValue(
        error.response?.data?.message || 'Failed to fetch gap score detail'
      );
    }
  }
);

/**
 * 获取技能需求预测。
 */
export const fetchForecast = createAsyncThunk(
  'analytics/fetchForecast',
  async (
    params: { skillId: number; industryId?: number; horizonDays?: number },
    { rejectWithValue }
  ) => {
    try {
      const forecast = await analyticsService.getForecast(params);
      return forecast;
    } catch (error: any) {
      return rejectWithValue(
        error.response?.data?.message || 'Failed to fetch forecast'
      );
    }
  }
);

/**
 * 获取雷达图数据。
 */
export const fetchRadarData = createAsyncThunk(
  'analytics/fetchRadarData',
  async (
    params: { industryId?: number; skillIds?: number[] },
    { rejectWithValue }
  ) => {
    try {
      const data = await analyticsService.getRadarData(params);
      return data;
    } catch (error: any) {
      return rejectWithValue(
        error.response?.data?.message || 'Failed to fetch radar data'
      );
    }
  }
);

/**
 * 获取技能的趋势数据。
 */
export const fetchTrends = createAsyncThunk(
  'analytics/fetchTrends',
  async (
    params: { skillIds: number[]; period?: string },
    { rejectWithValue }
  ) => {
    try {
      const trends = await analyticsService.getTrends(params);
      return trends;
    } catch (error: any) {
      return rejectWithValue(
        error.response?.data?.message || 'Failed to fetch trends'
      );
    }
  }
);

/**
 * 获取多个技能或行业的比较数据。
 */
export const fetchComparisonData = createAsyncThunk(
  'analytics/fetchComparisonData',
  async (
    params: {
      type: 'skills' | 'industries';
      ids: number[];
    },
    { rejectWithValue }
  ) => {
    try {
      const data = await analyticsService.getComparisonData(params);
      return { type: params.type, data };
    } catch (error: any) {
      return rejectWithValue(
        error.response?.data?.message || 'Failed to fetch comparison data'
      );
    }
  }
);

// Analytics slice
const analyticsSlice = createSlice({
  name: 'analytics',
  initialState,
  reducers: {
    // 设置筛选器
    setFilters: (state, action: PayloadAction<AnalyticsFilters>) => {
      state.filters = action.payload;
    },
    // 清除筛选器
    clearFilters: (state) => {
      state.filters = {};
    },
    // 设置选中的差距分数
    setSelectedGapScore: (state, action: PayloadAction<GapScore | null>) => {
      state.selectedGapScore = action.payload;
    },
    // 清除预测
    clearForecast: (state) => {
      state.forecast = null;
    },
    // 清除比较数据
    clearComparisonData: (state) => {
      state.comparisonData = { skills: [], industries: [] };
    },
    // 清除错误
    clearError: (state) => {
      state.error = null;
    },
  },
  extraReducers: (builder) => {
    // 获取差距分数
    builder
      .addCase(fetchGapScores.pending, (state) => {
        state.isLoading = true;
        state.error = null;
      })
      .addCase(fetchGapScores.fulfilled, (state, action) => {
        state.isLoading = false;
        state.gapScores = action.payload;
      })
      .addCase(fetchGapScores.rejected, (state, action) => {
        state.isLoading = false;
        state.error = action.payload as string;
      });

    // 获取差距分数详情
    builder
      .addCase(fetchGapScoreDetail.pending, (state) => {
        state.isLoading = true;
      })
      .addCase(fetchGapScoreDetail.fulfilled, (state, action) => {
        state.isLoading = false;
        state.selectedGapScore = action.payload;
      })
      .addCase(fetchGapScoreDetail.rejected, (state, action) => {
        state.isLoading = false;
        state.error = action.payload as string;
      });

    // 获取预测
    builder
      .addCase(fetchForecast.pending, (state) => {
        state.isForecastLoading = true;
        state.error = null;
      })
      .addCase(fetchForecast.fulfilled, (state, action) => {
        state.isForecastLoading = false;
        state.forecast = action.payload;
      })
      .addCase(fetchForecast.rejected, (state, action) => {
        state.isForecastLoading = false;
        state.error = action.payload as string;
      });

    // 获取雷达图数据
    builder
      .addCase(fetchRadarData.pending, (state) => {
        state.isLoading = true;
      })
      .addCase(fetchRadarData.fulfilled, (state, action) => {
        state.isLoading = false;
        state.radarData = action.payload;
      })
      .addCase(fetchRadarData.rejected, (state, action) => {
        state.isLoading = false;
        state.error = action.payload as string;
      });

    // 获取趋势
    builder
      .addCase(fetchTrends.pending, (state) => {
        state.isLoading = true;
      })
      .addCase(fetchTrends.fulfilled, (state, action) => {
        state.isLoading = false;
        state.trends = action.payload;
      })
      .addCase(fetchTrends.rejected, (state, action) => {
        state.isLoading = false;
        state.error = action.payload as string;
      });

    // 获取比较数据
    builder
      .addCase(fetchComparisonData.pending, (state) => {
        state.isLoading = true;
      })
      .addCase(fetchComparisonData.fulfilled, (state, action) => {
        state.isLoading = false;
        if (action.payload.type === 'skills') {
          state.comparisonData.skills = action.payload.data;
        } else {
          state.comparisonData.industries = action.payload.data;
        }
      })
      .addCase(fetchComparisonData.rejected, (state, action) => {
        state.isLoading = false;
        state.error = action.payload as string;
      });
  },
});

export const {
  setFilters,
  clearFilters,
  setSelectedGapScore,
  clearForecast,
  clearComparisonData,
  clearError,
} = analyticsSlice.actions;
export default analyticsSlice.reducer;
