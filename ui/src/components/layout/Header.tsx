'use client';

import Link from 'next/link';
import { usePathname } from 'next/navigation';
import UserMenu from './UserMenu';
import WorkspaceSwitcher from './WorkspaceSwitcher';

const navItems = [
  { href: '/dashboard', label: 'Dashboard' },
  { href: '/tasks', label: 'Tasks' },
  { href: '/audit', label: 'Audit' },
  { href: '/agents', label: 'Agents' },
  { href: '/pipelines', label: 'Pipelines' },
  { href: '/settings', label: 'Settings' },
];

export default function Header() {
  const pathname = usePathname();

  return (
    <header className="sticky top-0 z-50 border-b border-border/60 bg-card/95 backdrop-blur-lg">
      <div className="mx-auto flex h-14 max-w-7xl items-center justify-between px-6">
        <div className="flex items-center gap-3">
          <Link href="/" className="flex items-center gap-2 text-sm font-semibold tracking-tight">
            <svg width="18" height="18" viewBox="0 0 20 20" fill="none" aria-hidden="true" className="text-primary">
              {/* Oyster shell body — irregular oval, wider at opening */}
              <path d="M10 1.5 C7.5 1.5 5 2.8 3.5 5 C2 7.2 2 10 3 12.5 C4 15 6 16.8 9 17.5 C9.5 17.6 10 17.7 10 17.7 C10 17.7 10.5 17.6 11 17.5 C14 16.8 16 15 17 12.5 C18 10 18 7.2 16.5 5 C15 2.8 12.5 1.5 10 1.5 Z" stroke="currentColor" strokeWidth="1.3" fill="none" strokeLinejoin="round"/>
              {/* Radiating ridges from the hinge (top) */}
              <path d="M10 2 Q7.2 6.5 6.5 13" stroke="currentColor" strokeWidth="0.75" fill="none" strokeLinecap="round" opacity="0.45"/>
              <path d="M10 2 Q9 7.5 8.8 14.5" stroke="currentColor" strokeWidth="0.75" fill="none" strokeLinecap="round" opacity="0.45"/>
              <path d="M10 2 Q11 7.5 11.2 14.5" stroke="currentColor" strokeWidth="0.75" fill="none" strokeLinecap="round" opacity="0.45"/>
              <path d="M10 2 Q12.8 6.5 13.5 13" stroke="currentColor" strokeWidth="0.75" fill="none" strokeLinecap="round" opacity="0.45"/>
              {/* Umbo (hinge dot) */}
              <circle cx="10" cy="2" r="1.1" fill="currentColor" opacity="0.65"/>
            </svg>
            HealthOyster
          </Link>
          <div className="h-4 w-px bg-border/60" />
          <WorkspaceSwitcher />
        </div>
        <div className="flex items-center gap-4">
          <nav className="flex items-center gap-1">
            {navItems.map(({ href, label }) => {
              const active = pathname === href || pathname.startsWith(href + '/');
              return (
                <Link
                  key={href}
                  href={href}
                  className={`rounded-md px-3 py-1.5 text-xs transition-colors ${
                    active
                      ? 'bg-primary/8 text-primary font-medium'
                      : 'text-muted hover:text-foreground'
                  }`}
                >
                  {label}
                </Link>
              );
            })}
          </nav>
          <div className="h-4 w-px bg-border/60" />
          <UserMenu />
        </div>
      </div>
    </header>
  );
}
