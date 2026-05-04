'use client';

import Image from 'next/image';
import { useSession, signOut } from 'next-auth/react';
import Link from 'next/link';

export default function UserMenu() {
  const { data: session, status } = useSession();

  if (status === 'loading') {
    return <div className="h-6 w-6 rounded-full bg-border/60 animate-pulse" />;
  }

  if (!session?.user) {
    return (
      <Link
        href="/login"
        className="rounded-md px-3 py-1.5 text-xs text-muted transition-colors hover:text-foreground"
      >
        Sign in
      </Link>
    );
  }

  return (
    <div className="flex items-center gap-2">
      {session.user.image ? (
        <Image
          src={session.user.image}
          alt={session.user.name || ''}
          width={24}
          height={24}
          className="rounded-full"
        />
      ) : (
        <div className="flex h-6 w-6 items-center justify-center rounded-full bg-primary/10 text-[10px] font-medium text-primary">
          {session.user.name?.charAt(0) || '?'}
        </div>
      )}
      <button
        onClick={() => signOut({ callbackUrl: '/' })}
        className="rounded-md px-2 py-1 text-[11px] text-muted transition-colors hover:text-foreground"
      >
        Sign out
      </button>
    </div>
  );
}
