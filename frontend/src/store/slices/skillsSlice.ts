/**
 * IMDRS V2.0 Skills Redux Slice
 *
 * Manages skill data state including:
 * - Skill list and details
 * - Skill search and filtering
 * - Skill demand data
 * - User skills
 */

import { createSlice, createAsyncThunk, PayloadAction } from '@reduxjs/toolkit';
import { skillsService } from '@/services/api/skillsService';
import type { Skill, SkillWithGap, SkillFilters, PaginatedResponse } from '@/types';

// Skills state interface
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

// Initial state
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

// Async thunks

/**
 * Fetch paginated skills list.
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
 * Fetch single skill by ID.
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
 * Fetch skills with gap scores for an industry.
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
 * Fetch related skills for a skill.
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
 * Fetch user's skills.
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
 * Add skill to user profile.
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
 * Search skills by query.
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
    // Set filters
    setFilters: (state, action: PayloadAction<SkillFilters>) => {
      state.filters = action.payload;
    },
    // Clear filters
    clearFilters: (state) => {
      state.filters = {};
    },
    // Set selected skill
    setSelectedSkill: (state, action: PayloadAction<Skill | null>) => {
      state.selectedSkill = action.payload;
    },
    // Clear error
    clearError: (state) => {
      state.error = null;
    },
  },
  extraReducers: (builder) => {
    // Fetch skills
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

    // Fetch skill by ID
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

    // Fetch skills with gap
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

    // Fetch related skills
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

    // Fetch user skills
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

    // Add user skill
    builder.addCase(addUserSkill.fulfilled, (state, action) => {
      state.userSkills.push(action.payload);
    });

    // Search skills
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
