/**
 * IMDRS V2.0 Workspaces Redux Slice
 *
 * Manages collaborative workspace state including:
 * - Workspace CRUD operations
 * - Workspace members
 * - Shared analyses
 */

import { createSlice, createAsyncThunk, PayloadAction } from '@reduxjs/toolkit';
import { workspacesService } from '@/services/api/workspacesService';
import type { Workspace, WorkspaceMember, SharedAnalysis } from '@/types';

// Workspaces state interface
interface WorkspacesState {
  items: Workspace[];
  selectedWorkspace: Workspace | null;
  members: WorkspaceMember[];
  sharedAnalyses: SharedAnalysis[];
  isLoading: boolean;
  error: string | null;
}

// Initial state
const initialState: WorkspacesState = {
  items: [],
  selectedWorkspace: null,
  members: [],
  sharedAnalyses: [],
  isLoading: false,
  error: null,
};

// Async thunks

/**
 * Fetch user's workspaces.
 */
export const fetchWorkspaces = createAsyncThunk(
  'workspaces/fetchWorkspaces',
  async (_, { rejectWithValue }) => {
    try {
      const workspaces = await workspacesService.getWorkspaces();
      return workspaces;
    } catch (error: any) {
      return rejectWithValue(
        error.response?.data?.message || 'Failed to fetch workspaces'
      );
    }
  }
);

/**
 * Fetch workspace by ID.
 */
export const fetchWorkspaceById = createAsyncThunk(
  'workspaces/fetchWorkspaceById',
  async (id: string, { rejectWithValue }) => {
    try {
      const workspace = await workspacesService.getWorkspaceById(id);
      return workspace;
    } catch (error: any) {
      return rejectWithValue(
        error.response?.data?.message || 'Failed to fetch workspace'
      );
    }
  }
);

/**
 * Create new workspace.
 */
export const createWorkspace = createAsyncThunk(
  'workspaces/createWorkspace',
  async (
    data: { name: string; description?: string },
    { rejectWithValue }
  ) => {
    try {
      const workspace = await workspacesService.createWorkspace(data);
      return workspace;
    } catch (error: any) {
      return rejectWithValue(
        error.response?.data?.message || 'Failed to create workspace'
      );
    }
  }
);

/**
 * Update workspace.
 */
export const updateWorkspace = createAsyncThunk(
  'workspaces/updateWorkspace',
  async (
    data: { id: string; name?: string; description?: string },
    { rejectWithValue }
  ) => {
    try {
      const workspace = await workspacesService.updateWorkspace(data);
      return workspace;
    } catch (error: any) {
      return rejectWithValue(
        error.response?.data?.message || 'Failed to update workspace'
      );
    }
  }
);

/**
 * Delete workspace.
 */
export const deleteWorkspace = createAsyncThunk(
  'workspaces/deleteWorkspace',
  async (id: string, { rejectWithValue }) => {
    try {
      await workspacesService.deleteWorkspace(id);
      return id;
    } catch (error: any) {
      return rejectWithValue(
        error.response?.data?.message || 'Failed to delete workspace'
      );
    }
  }
);

/**
 * Fetch workspace members.
 */
export const fetchWorkspaceMembers = createAsyncThunk(
  'workspaces/fetchMembers',
  async (workspaceId: string, { rejectWithValue }) => {
    try {
      const members = await workspacesService.getWorkspaceMembers(workspaceId);
      return members;
    } catch (error: any) {
      return rejectWithValue(
        error.response?.data?.message || 'Failed to fetch members'
      );
    }
  }
);

/**
 * Add member to workspace.
 */
export const addWorkspaceMember = createAsyncThunk(
  'workspaces/addMember',
  async (
    data: { workspaceId: string; email: string; role: string },
    { rejectWithValue }
  ) => {
    try {
      const member = await workspacesService.addMember(data);
      return member;
    } catch (error: any) {
      return rejectWithValue(
        error.response?.data?.message || 'Failed to add member'
      );
    }
  }
);

/**
 * Remove member from workspace.
 */
export const removeWorkspaceMember = createAsyncThunk(
  'workspaces/removeMember',
  async (
    data: { workspaceId: string; userId: string },
    { rejectWithValue }
  ) => {
    try {
      await workspacesService.removeMember(data);
      return data.userId;
    } catch (error: any) {
      return rejectWithValue(
        error.response?.data?.message || 'Failed to remove member'
      );
    }
  }
);

/**
 * Share analysis in workspace.
 */
export const shareAnalysis = createAsyncThunk(
  'workspaces/shareAnalysis',
  async (
    data: {
      workspaceId: string;
      title: string;
      type: string;
      data: any;
    },
    { rejectWithValue }
  ) => {
    try {
      const analysis = await workspacesService.shareAnalysis(data);
      return analysis;
    } catch (error: any) {
      return rejectWithValue(
        error.response?.data?.message || 'Failed to share analysis'
      );
    }
  }
);

/**
 * Fetch shared analyses in workspace.
 */
export const fetchSharedAnalyses = createAsyncThunk(
  'workspaces/fetchSharedAnalyses',
  async (workspaceId: string, { rejectWithValue }) => {
    try {
      const analyses = await workspacesService.getSharedAnalyses(workspaceId);
      return analyses;
    } catch (error: any) {
      return rejectWithValue(
        error.response?.data?.message || 'Failed to fetch shared analyses'
      );
    }
  }
);

// Workspaces slice
const workspacesSlice = createSlice({
  name: 'workspaces',
  initialState,
  reducers: {
    // Set selected workspace
    setSelectedWorkspace: (state, action: PayloadAction<Workspace | null>) => {
      state.selectedWorkspace = action.payload;
    },
    // Clear error
    clearError: (state) => {
      state.error = null;
    },
  },
  extraReducers: (builder) => {
    // Fetch workspaces
    builder
      .addCase(fetchWorkspaces.pending, (state) => {
        state.isLoading = true;
        state.error = null;
      })
      .addCase(fetchWorkspaces.fulfilled, (state, action) => {
        state.isLoading = false;
        state.items = action.payload;
      })
      .addCase(fetchWorkspaces.rejected, (state, action) => {
        state.isLoading = false;
        state.error = action.payload as string;
      });

    // Fetch workspace by ID
    builder
      .addCase(fetchWorkspaceById.pending, (state) => {
        state.isLoading = true;
      })
      .addCase(fetchWorkspaceById.fulfilled, (state, action) => {
        state.isLoading = false;
        state.selectedWorkspace = action.payload;
      })
      .addCase(fetchWorkspaceById.rejected, (state, action) => {
        state.isLoading = false;
        state.error = action.payload as string;
      });

    // Create workspace
    builder
      .addCase(createWorkspace.pending, (state) => {
        state.isLoading = true;
      })
      .addCase(createWorkspace.fulfilled, (state, action) => {
        state.isLoading = false;
        state.items.push(action.payload);
      })
      .addCase(createWorkspace.rejected, (state, action) => {
        state.isLoading = false;
        state.error = action.payload as string;
      });

    // Update workspace
    builder
      .addCase(updateWorkspace.fulfilled, (state, action) => {
        const index = state.items.findIndex(
          (w) => w.id === action.payload.id
        );
        if (index !== -1) {
          state.items[index] = action.payload;
        }
        if (state.selectedWorkspace?.id === action.payload.id) {
          state.selectedWorkspace = action.payload;
        }
      });

    // Delete workspace
    builder
      .addCase(deleteWorkspace.fulfilled, (state, action) => {
        state.items = state.items.filter((w) => w.id !== action.payload);
        if (state.selectedWorkspace?.id === action.payload) {
          state.selectedWorkspace = null;
        }
      });

    // Fetch members
    builder
      .addCase(fetchWorkspaceMembers.pending, (state) => {
        state.isLoading = true;
      })
      .addCase(fetchWorkspaceMembers.fulfilled, (state, action) => {
        state.isLoading = false;
        state.members = action.payload;
      })
      .addCase(fetchWorkspaceMembers.rejected, (state, action) => {
        state.isLoading = false;
        state.error = action.payload as string;
      });

    // Add member
    builder.addCase(addWorkspaceMember.fulfilled, (state, action) => {
      state.members.push(action.payload);
    });

    // Remove member
    builder.addCase(removeWorkspaceMember.fulfilled, (state, action) => {
      state.members = state.members.filter(
        (m) => m.userId !== action.payload
      );
    });

    // Share analysis
    builder.addCase(shareAnalysis.fulfilled, (state, action) => {
      state.sharedAnalyses.push(action.payload);
    });

    // Fetch shared analyses
    builder
      .addCase(fetchSharedAnalyses.pending, (state) => {
        state.isLoading = true;
      })
      .addCase(fetchSharedAnalyses.fulfilled, (state, action) => {
        state.isLoading = false;
        state.sharedAnalyses = action.payload;
      })
      .addCase(fetchSharedAnalyses.rejected, (state, action) => {
        state.isLoading = false;
        state.error = action.payload as string;
      });
  },
});

export const { setSelectedWorkspace, clearError } = workspacesSlice.actions;
export default workspacesSlice.reducer;
