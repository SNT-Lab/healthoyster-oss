'use client';

import { createContext, useCallback, useContext, useEffect, useState } from 'react';
import { clientApi } from './api';
import type { Workspace } from './types';

interface WorkspaceContextValue {
  workspaces: Workspace[];
  activeWorkspace: Workspace | null;
  setActiveWorkspace: (ws: Workspace | null) => void;
  refreshWorkspaces: () => Promise<void>;
  loading: boolean;
}

const WorkspaceContext = createContext<WorkspaceContextValue>({
  workspaces: [],
  activeWorkspace: null,
  setActiveWorkspace: () => {},
  refreshWorkspaces: async () => {},
  loading: true,
});

export function WorkspaceProvider({ children }: { children: React.ReactNode }) {
  const [workspaces, setWorkspaces] = useState<Workspace[]>([]);
  const [activeWorkspace, setActiveWorkspaceState] = useState<Workspace | null>(null);
  const [loading, setLoading] = useState(true);

  const refreshWorkspaces = useCallback(async () => {
    try {
      const wsList = await clientApi.listWorkspaces();
      setWorkspaces(wsList);

      const storedId = typeof window !== 'undefined'
        ? localStorage.getItem('healthoyster_workspace_id')
        : null;

      if (storedId) {
        const match = wsList.find((ws) => ws.id === storedId);
        if (match) {
          setActiveWorkspaceState(match);
        } else if (wsList.length > 0) {
          setActiveWorkspaceState(wsList[0]);
        }
      } else if (wsList.length > 0) {
        setActiveWorkspaceState(wsList[0]);
      }
    } catch {
      // Backend may be unreachable
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    refreshWorkspaces();
  }, [refreshWorkspaces]);

  const setActiveWorkspace = useCallback((ws: Workspace | null) => {
    setActiveWorkspaceState(ws);
    if (ws) {
      localStorage.setItem('healthoyster_workspace_id', ws.id);
    } else {
      localStorage.removeItem('healthoyster_workspace_id');
    }
  }, []);

  return (
    <WorkspaceContext.Provider
      value={{ workspaces, activeWorkspace, setActiveWorkspace, refreshWorkspaces, loading }}
    >
      {children}
    </WorkspaceContext.Provider>
  );
}

export function useWorkspace() {
  return useContext(WorkspaceContext);
}
