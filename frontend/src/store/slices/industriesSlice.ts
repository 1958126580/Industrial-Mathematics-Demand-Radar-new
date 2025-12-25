/**
 * IMDRS V2.0 行业 Redux Slice
 *
 * 管理行业数据状态，包括：
 * - 行业列表和详情
 * - 行业部门
 * - 行业-技能关系
 */

import { createSlice, createAsyncThunk, PayloadAction } from '@reduxjs/toolkit';
import { industriesService } from '@/services/api/industriesService';
import type { Industry, IndustryWithStats, IndustryFilters } from '@/types';

// Industries state 接口
interface IndustriesState {
  items: Industry[];
  selectedIndustry: IndustryWithStats | null;
  topIndustries: IndustryWithStats[];
  pagination: {
    page: number;
    limit: number;
    total: number;
    totalPages: number;
  };
  filters: IndustryFilters;
  isLoading: boolean;
  error: string | null;
}

// 初始状态
const initialState: IndustriesState = {
  items: [],
  selectedIndustry: null,
  topIndustries: [],
  pagination: {
    page: 1,
    limit: 20,
    total: 0,
    totalPages: 0,
  },
  filters: {},
  isLoading: false,
  error: null,
};

// Async thunk

/**
 * 获取分页的行业列表。
 */
export const fetchIndustries = createAsyncThunk(
  'industries/fetchIndustries',
  async (
    params: { page?: number; limit?: number; filters?: IndustryFilters },
    { rejectWithValue }
  ) => {
    try {
      const response = await industriesService.getIndustries(params);
      return response;
    } catch (error: any) {
      return rejectWithValue(
        error.response?.data?.message || 'Failed to fetch industries'
      );
    }
  }
);

/**
 * 根据 ID 获取单个行业及其统计数据。
 */
export const fetchIndustryById = createAsyncThunk(
  'industries/fetchIndustryById',
  async (id: number, { rejectWithValue }) => {
    try {
      const industry = await industriesService.getIndustryById(id);
      return industry;
    } catch (error: any) {
      return rejectWithValue(
        error.response?.data?.message || 'Failed to fetch industry'
      );
    }
  }
);

/**
 * 根据需求获取热门行业。
 */
export const fetchTopIndustries = createAsyncThunk(
  'industries/fetchTopIndustries',
  async (limit: number = 10, { rejectWithValue }) => {
    try {
      const industries = await industriesService.getTopIndustries(limit);
      return industries;
    } catch (error: any) {
      return rejectWithValue(
        error.response?.data?.message || 'Failed to fetch top industries'
      );
    }
  }
);

/**
 * 获取某个特定技能的相关行业。
 */
export const fetchIndustriesForSkill = createAsyncThunk(
  'industries/fetchIndustriesForSkill',
  async (skillId: number, { rejectWithValue }) => {
    try {
      const industries = await industriesService.getIndustriesForSkill(skillId);
      return industries;
    } catch (error: any) {
      return rejectWithValue(
        error.response?.data?.message || 'Failed to fetch industries for skill'
      );
    }
  }
);

// Industries slice
const industriesSlice = createSlice({
  name: 'industries',
  initialState,
  reducers: {
    // 设置筛选器
    setFilters: (state, action: PayloadAction<IndustryFilters>) => {
      state.filters = action.payload;
    },
    // 清除筛选器
    clearFilters: (state) => {
      state.filters = {};
    },
    // 设置选中的行业
    setSelectedIndustry: (
      state,
      action: PayloadAction<IndustryWithStats | null>
    ) => {
      state.selectedIndustry = action.payload;
    },
    // 清除错误
    clearError: (state) => {
      state.error = null;
    },
  },
  extraReducers: (builder) => {
    // 获取行业列表
    builder
      .addCase(fetchIndustries.pending, (state) => {
        state.isLoading = true;
        state.error = null;
      })
      .addCase(fetchIndustries.fulfilled, (state, action) => {
        state.isLoading = false;
        state.items = action.payload.items;
        state.pagination = {
          page: action.payload.page,
          limit: action.payload.limit,
          total: action.payload.total,
          totalPages: action.payload.totalPages,
        };
      })
      .addCase(fetchIndustries.rejected, (state, action) => {
        state.isLoading = false;
        state.error = action.payload as string;
      });

    // 根据 ID 获取行业
    builder
      .addCase(fetchIndustryById.pending, (state) => {
        state.isLoading = true;
        state.error = null;
      })
      .addCase(fetchIndustryById.fulfilled, (state, action) => {
        state.isLoading = false;
        state.selectedIndustry = action.payload;
      })
      .addCase(fetchIndustryById.rejected, (state, action) => {
        state.isLoading = false;
        state.error = action.payload as string;
      });

    // 获取热门行业
    builder
      .addCase(fetchTopIndustries.pending, (state) => {
        state.isLoading = true;
      })
      .addCase(fetchTopIndustries.fulfilled, (state, action) => {
        state.isLoading = false;
        state.topIndustries = action.payload;
      })
      .addCase(fetchTopIndustries.rejected, (state, action) => {
        state.isLoading = false;
        state.error = action.payload as string;
      });

    // 获取技能的相关行业
    builder
      .addCase(fetchIndustriesForSkill.pending, (state) => {
        state.isLoading = true;
      })
      .addCase(fetchIndustriesForSkill.fulfilled, (state, action) => {
        state.isLoading = false;
        state.items = action.payload;
      })
      .addCase(fetchIndustriesForSkill.rejected, (state, action) => {
        state.isLoading = false;
        state.error = action.payload as string;
      });
  },
});

export const { setFilters, clearFilters, setSelectedIndustry, clearError } =
  industriesSlice.actions;
export default industriesSlice.reducer;
