'use client';

import { SessionProvider } from 'next-auth/react';
import { WorkspaceProvider } from '@/lib/workspace-context';

export default function Providers({ children }: { children: React.ReactNode }) {
  return (
    <SessionProvider>
      <WorkspaceProvider>{children}</WorkspaceProvider>
    </SessionProvider>
  );
}
