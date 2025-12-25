/**
 * IMDRS V2.0 工作空间 Redux Slice
 *
 * 管理协作工作空间状态，包括：
 * - 工作空间 CRUD 操作
 * - 工作空间成员
 * - 共享分析
 */

import { createSlice, createAsyncThunk, PayloadAction } from '@reduxjs/toolkit';
import { workspacesService } from '@/services/api/workspacesService';
import type { Workspace, WorkspaceMember, SharedAnalysis } from '@/types';

// Workspaces state 接口
interface WorkspacesState {
  items: Workspace[];
  selectedWorkspace: Workspace | null;
  members: WorkspaceMember[];
  sharedAnalyses: SharedAnalysis[];
  isLoading: boolean;
  error: string | null;
}

// 初始状态
const initialState: WorkspacesState = {
  items: [],
  selectedWorkspace: null,
  members: [],
  sharedAnalyses: [],
  isLoading: false,
  error: null,
};

// Async thunk

/**
 * 获取用户的工作空间。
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
 * 根据 ID 获取工作空间。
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
 * 创建新工作空间。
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
 * 更新工作空间。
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
 * 删除工作空间。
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
 * 获取工作空间成员。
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
 * 将成员添加到工作空间。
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
 * 从工作空间中移除成员。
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
 * 在工作空间中共享分析。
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
 * 获取工作空间中的共享分析。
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
    // 设置选中的工作空间
    setSelectedWorkspace: (state, action: PayloadAction<Workspace | null>) => {
      state.selectedWorkspace = action.payload;
    },
    // 清除错误
    clearError: (state) => {
      state.error = null;
    },
  },
  extraReducers: (builder) => {
    // 获取工作空间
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

    // 根据 ID 获取工作空间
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

    // 创建工作空间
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

    // 更新工作空间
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

    // 删除工作空间
    builder
      .addCase(deleteWorkspace.fulfilled, (state, action) => {
        state.items = state.items.filter((w) => w.id !== action.payload);
        if (state.selectedWorkspace?.id === action.payload) {
          state.selectedWorkspace = null;
        }
      });

    // 获取成员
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

    // 添加成员
    builder.addCase(addWorkspaceMember.fulfilled, (state, action) => {
      state.members.push(action.payload);
    });

    // 移除成员
    builder.addCase(removeWorkspaceMember.fulfilled, (state, action) => {
      state.members = state.members.filter(
        (m) => m.userId !== action.payload
      );
    });

    // 共享分析
    builder.addCase(shareAnalysis.fulfilled, (state, action) => {
      state.sharedAnalyses.push(action.payload);
    });

    // 获取共享分析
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
