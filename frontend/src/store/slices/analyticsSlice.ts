/**
 * IMDRS V2.0 Analytics Redux Slice
 *
 * Manages analytics data state including:
 * - Gap scores
 * - Forecasts
 * - Radar chart data
 * - Trend analysis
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

// Analytics state interface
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

// Initial state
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

// Async thunks

/**
 * Fetch gap scores for skills in an industry.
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
 * Fetch gap score for a specific skill-industry pair.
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
 * Fetch skill demand forecast.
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
 * Fetch radar chart data.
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
 * Fetch trend data for skills.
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
 * Fetch comparison data for multiple skills or industries.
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
    // Set filters
    setFilters: (state, action: PayloadAction<AnalyticsFilters>) => {
      state.filters = action.payload;
    },
    // Clear filters
    clearFilters: (state) => {
      state.filters = {};
    },
    // Set selected gap score
    setSelectedGapScore: (state, action: PayloadAction<GapScore | null>) => {
      state.selectedGapScore = action.payload;
    },
    // Clear forecast
    clearForecast: (state) => {
      state.forecast = null;
    },
    // Clear comparison data
    clearComparisonData: (state) => {
      state.comparisonData = { skills: [], industries: [] };
    },
    // Clear error
    clearError: (state) => {
      state.error = null;
    },
  },
  extraReducers: (builder) => {
    // Fetch gap scores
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

    // Fetch gap score detail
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

    // Fetch forecast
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

    // Fetch radar data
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

    // Fetch trends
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

    // Fetch comparison data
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
