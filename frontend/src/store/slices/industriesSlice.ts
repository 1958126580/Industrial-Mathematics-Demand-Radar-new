/**
 * IMDRS V2.0 Industries Redux Slice
 *
 * Manages industry data state including:
 * - Industry list and details
 * - Industry sectors
 * - Industry-skill relationships
 */

import { createSlice, createAsyncThunk, PayloadAction } from '@reduxjs/toolkit';
import { industriesService } from '@/services/api/industriesService';
import type { Industry, IndustryWithStats, IndustryFilters } from '@/types';

// Industries state interface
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

// Initial state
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

// Async thunks

/**
 * Fetch paginated industries list.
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
 * Fetch single industry by ID with statistics.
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
 * Fetch top industries by demand.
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
 * Fetch industries for a specific skill.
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
    // Set filters
    setFilters: (state, action: PayloadAction<IndustryFilters>) => {
      state.filters = action.payload;
    },
    // Clear filters
    clearFilters: (state) => {
      state.filters = {};
    },
    // Set selected industry
    setSelectedIndustry: (
      state,
      action: PayloadAction<IndustryWithStats | null>
    ) => {
      state.selectedIndustry = action.payload;
    },
    // Clear error
    clearError: (state) => {
      state.error = null;
    },
  },
  extraReducers: (builder) => {
    // Fetch industries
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

    // Fetch industry by ID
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

    // Fetch top industries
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

    // Fetch industries for skill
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
