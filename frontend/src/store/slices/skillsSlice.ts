/**
 * IMDRS V2.0 技能 Redux Slice
 *
 * 管理技能数据状态，包括：
 * - 技能列表和详情
 * - 技能搜索和筛选
 * - 技能需求数据
 * - 用户技能
 */

import { createSlice, createAsyncThunk, PayloadAction } from '@reduxjs/toolkit';
import { skillsService } from '@/services/api/skillsService';
import type { Skill, SkillWithGap, SkillFilters, PaginatedResponse } from '@/types';

// Skills state 接口
interface SkillsState {
  items: Skill[];
  selectedSkill: Skill | null;
  skillsWithGap: SkillWithGap[];
  userSkills: Skill[];
  relatedSkills: Skill[];
  pagination: {
    page: number;
    limit: number;
    total: number;
    totalPages: number;
  };
  filters: SkillFilters;
  isLoading: boolean;
  error: string | null;
}

// 初始状态
const initialState: SkillsState = {
  items: [],
  selectedSkill: null,
  skillsWithGap: [],
  userSkills: [],
  relatedSkills: [],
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
 * 获取分页的技能列表。
 */
export const fetchSkills = createAsyncThunk(
  'skills/fetchSkills',
  async (
    params: { page?: number; limit?: number; filters?: SkillFilters },
    { rejectWithValue }
  ) => {
    try {
      const response = await skillsService.getSkills(params);
      return response;
    } catch (error: any) {
      return rejectWithValue(
        error.response?.data?.message || 'Failed to fetch skills'
      );
    }
  }
);

/**
 * 根据 ID 获取单个技能。
 */
export const fetchSkillById = createAsyncThunk(
  'skills/fetchSkillById',
  async (id: number, { rejectWithValue }) => {
    try {
      const skill = await skillsService.getSkillById(id);
      return skill;
    } catch (error: any) {
      return rejectWithValue(
        error.response?.data?.message || 'Failed to fetch skill'
      );
    }
  }
);

/**
 * 获取某个行业的技能差距分数。
 */
export const fetchSkillsWithGap = createAsyncThunk(
  'skills/fetchSkillsWithGap',
  async (industryId: number, { rejectWithValue }) => {
    try {
      const skills = await skillsService.getSkillsWithGap(industryId);
      return skills;
    } catch (error: any) {
      return rejectWithValue(
        error.response?.data?.message || 'Failed to fetch gap scores'
      );
    }
  }
);

/**
 * 获取某个技能的相关技能。
 */
export const fetchRelatedSkills = createAsyncThunk(
  'skills/fetchRelatedSkills',
  async (skillId: number, { rejectWithValue }) => {
    try {
      const skills = await skillsService.getRelatedSkills(skillId);
      return skills;
    } catch (error: any) {
      return rejectWithValue(
        error.response?.data?.message || 'Failed to fetch related skills'
      );
    }
  }
);

/**
 * 获取用户的技能。
 */
export const fetchUserSkills = createAsyncThunk(
  'skills/fetchUserSkills',
  async (_, { rejectWithValue }) => {
    try {
      const skills = await skillsService.getUserSkills();
      return skills;
    } catch (error: any) {
      return rejectWithValue(
        error.response?.data?.message || 'Failed to fetch user skills'
      );
    }
  }
);

/**
 * 将技能添加到用户配置文件。
 */
export const addUserSkill = createAsyncThunk(
  'skills/addUserSkill',
  async (
    data: { skillId: number; proficiencyLevel: number },
    { rejectWithValue }
  ) => {
    try {
      const skill = await skillsService.addUserSkill(data);
      return skill;
    } catch (error: any) {
      return rejectWithValue(
        error.response?.data?.message || 'Failed to add skill'
      );
    }
  }
);

/**
 * 根据查询搜索技能。
 */
export const searchSkills = createAsyncThunk(
  'skills/searchSkills',
  async (query: string, { rejectWithValue }) => {
    try {
      const skills = await skillsService.searchSkills(query);
      return skills;
    } catch (error: any) {
      return rejectWithValue(
        error.response?.data?.message || 'Search failed'
      );
    }
  }
);

// Skills slice
const skillsSlice = createSlice({
  name: 'skills',
  initialState,
  reducers: {
    // 设置筛选器
    setFilters: (state, action: PayloadAction<SkillFilters>) => {
      state.filters = action.payload;
    },
    // 清除筛选器
    clearFilters: (state) => {
      state.filters = {};
    },
    // 设置选中的技能
    setSelectedSkill: (state, action: PayloadAction<Skill | null>) => {
      state.selectedSkill = action.payload;
    },
    // 清除错误
    clearError: (state) => {
      state.error = null;
    },
  },
  extraReducers: (builder) => {
    // 获取技能列表
    builder
      .addCase(fetchSkills.pending, (state) => {
        state.isLoading = true;
        state.error = null;
      })
      .addCase(fetchSkills.fulfilled, (state, action) => {
        state.isLoading = false;
        state.items = action.payload.items;
        state.pagination = {
          page: action.payload.page,
          limit: action.payload.limit,
          total: action.payload.total,
          totalPages: action.payload.totalPages,
        };
      })
      .addCase(fetchSkills.rejected, (state, action) => {
        state.isLoading = false;
        state.error = action.payload as string;
      });

    // 根据 ID 获取技能
    builder
      .addCase(fetchSkillById.pending, (state) => {
        state.isLoading = true;
        state.error = null;
      })
      .addCase(fetchSkillById.fulfilled, (state, action) => {
        state.isLoading = false;
        state.selectedSkill = action.payload;
      })
      .addCase(fetchSkillById.rejected, (state, action) => {
        state.isLoading = false;
        state.error = action.payload as string;
      });

    // 获取技能差距
    builder
      .addCase(fetchSkillsWithGap.pending, (state) => {
        state.isLoading = true;
      })
      .addCase(fetchSkillsWithGap.fulfilled, (state, action) => {
        state.isLoading = false;
        state.skillsWithGap = action.payload;
      })
      .addCase(fetchSkillsWithGap.rejected, (state, action) => {
        state.isLoading = false;
        state.error = action.payload as string;
      });

    // 获取相关技能
    builder
      .addCase(fetchRelatedSkills.pending, (state) => {
        state.isLoading = true;
      })
      .addCase(fetchRelatedSkills.fulfilled, (state, action) => {
        state.isLoading = false;
        state.relatedSkills = action.payload;
      })
      .addCase(fetchRelatedSkills.rejected, (state, action) => {
        state.isLoading = false;
        state.error = action.payload as string;
      });

    // 获取用户技能
    builder
      .addCase(fetchUserSkills.pending, (state) => {
        state.isLoading = true;
      })
      .addCase(fetchUserSkills.fulfilled, (state, action) => {
        state.isLoading = false;
        state.userSkills = action.payload;
      })
      .addCase(fetchUserSkills.rejected, (state, action) => {
        state.isLoading = false;
        state.error = action.payload as string;
      });

    // 添加用户技能
    builder.addCase(addUserSkill.fulfilled, (state, action) => {
      state.userSkills.push(action.payload);
    });

    // 搜索技能
    builder
      .addCase(searchSkills.pending, (state) => {
        state.isLoading = true;
      })
      .addCase(searchSkills.fulfilled, (state, action) => {
        state.isLoading = false;
        state.items = action.payload;
      })
      .addCase(searchSkills.rejected, (state, action) => {
        state.isLoading = false;
        state.error = action.payload as string;
      });
  },
});

export const { setFilters, clearFilters, setSelectedSkill, clearError } =
  skillsSlice.actions;
export default skillsSlice.reducer;
