/**
 * Role-Aware Navigation Component
 * Shows different menu items based on user role (Admin vs Trader)
 */

'use client';

import React from 'react';
import Link from 'next/link';
import { usePathname } from 'next/navigation';
import { useAuth } from '@/lib/auth-context';
import {
  LayoutDashboard,
  TrendingUp,
  BarChart3,
  Settings,
  LogOut,
  Menu,
  X,
  Users,
  Shield,
  Activity,
} from 'lucide-react';
import { useState } from 'react';

interface NavItem {
  href: string;
  label: string;
  icon: React.ReactNode;
  badge?: string;
}

export function Navigation() {
  const pathname = usePathname();
  const { user, isAdmin, isTrader, logout } = useAuth();
  const [isOpen, setIsOpen] = useState(false);

  // Trader navigation items
  const traderNav: NavItem[] = [
    {
      href: '/dashboard',
      label: 'Dashboard',
      icon: <LayoutDashboard className="w-4 h-4" />,
    },
    {
      href: '/dashboard/trading',
      label: 'Trading',
      icon: <TrendingUp className="w-4 h-4" />,
    },
    {
      href: '/dashboard/strategy-control',
      label: 'Strategies',
      icon: <BarChart3 className="w-4 h-4" />,
    },
    {
      href: '/dashboard/history',
      label: 'History',
      icon: <Activity className="w-4 h-5" />,
    },
    {
      href: '/dashboard/settings',
      label: 'Settings',
      icon: <Settings className="w-4 h-4" />,
    },
  ];

  // Admin navigation items
  const adminNav: NavItem[] = [
    {
      href: '/dashboard/admin',
      label: 'Admin Dashboard',
      icon: <Shield className="w-4 h-4" />,
    },
    {
      href: '/dashboard/admin/users',
      label: 'Users',
      icon: <Users className="w-4 h-4" />,
    },
    {
      href: '/dashboard/admin/risk',
      label: 'Risk Management',
      icon: <BarChart3 className="w-4 h-4" />,
    },
    {
      href: '/dashboard/admin/system',
      label: 'System',
      icon: <Activity className="w-4 h-4" />,
    },
    {
      href: '/dashboard/settings',
      label: 'Settings',
      icon: <Settings className="w-4 h-4" />,
    },
  ];

  const navItems = isAdmin ? adminNav : traderNav;

  const isActive = (href: string) => {
    return pathname === href || pathname.startsWith(href + '/');
  };

  return (
    <nav className="sticky top-0 z-40 border-b border-border/40 bg-background/95 backdrop-blur supports-[backdrop-filter]:bg-background/60">
      <div className="flex items-center justify-between h-16 px-4">
        {/* Logo / Brand */}
        <Link href="/dashboard" className="flex items-center gap-2 font-bold text-lg">
          <div className="w-8 h-8 rounded bg-gradient-to-br from-accent to-accent/50 flex items-center justify-center text-white">
            AT
          </div>
          <span className="hidden sm:inline">AI Trader</span>
        </Link>

        {/* Desktop Navigation */}
        <div className="hidden md:flex items-center gap-1">
          {navItems.map((item) => (
            <Link
              key={item.href}
              href={item.href}
              className={`
                flex items-center gap-2 px-3 py-2 rounded-md text-sm font-medium
                transition-colors duration-200
                ${
                  isActive(item.href)
                    ? 'bg-accent text-white'
                    : 'text-muted-foreground hover:text-foreground hover:bg-accent/10'
                }
              `}
            >
              {item.icon}
              {item.label}
              {item.badge && (
                <span className="ml-2 px-2 py-0.5 rounded-full bg-red-500/20 text-red-600 text-xs">
                  {item.badge}
                </span>
              )}
            </Link>
          ))}
        </div>

        {/* Right side - User info and mobile menu */}
        <div className="flex items-center gap-4">
          {/* User info (desktop only) */}
          <div className="hidden sm:flex flex-col items-end text-sm">
            <p className="font-medium">{user?.email}</p>
            <p className="text-xs text-muted-foreground">{isAdmin ? 'Administrator' : 'Trader'}</p>
          </div>

          {/* Logout button */}
          <button
            onClick={logout}
            className="flex items-center gap-2 px-3 py-2 rounded-md text-sm text-muted-foreground hover:text-foreground hover:bg-accent/10 transition-colors"
            title="Logout"
          >
            <LogOut className="w-4 h-4" />
            <span className="hidden sm:inline">Logout</span>
          </button>

          {/* Mobile menu button */}
          <button
            onClick={() => setIsOpen(!isOpen)}
            className="md:hidden p-2 hover:bg-accent/10 rounded-md"
          >
            {isOpen ? <X className="w-5 h-5" /> : <Menu className="w-5 h-5" />}
          </button>
        </div>
      </div>

      {/* Mobile Navigation */}
      {isOpen && (
        <div className="md:hidden border-t border-border/40 bg-background/50 backdrop-blur">
          <div className="flex flex-col py-2">
            {navItems.map((item) => (
              <Link
                key={item.href}
                href={item.href}
                onClick={() => setIsOpen(false)}
                className={`
                  flex items-center gap-3 px-4 py-3 text-sm font-medium
                  transition-colors duration-200
                  ${
                    isActive(item.href)
                      ? 'bg-accent text-white'
                      : 'text-muted-foreground hover:text-foreground hover:bg-accent/10'
                  }
                `}
              >
                {item.icon}
                {item.label}
              </Link>
            ))}
          </div>
        </div>
      )}
    </nav>
  );
}

/**
 * Conditional Navigation - Only show for authenticated users
 */
export function ConditionalNavigation() {
  const { isAuthenticated, isLoading } = useAuth();

  if (isLoading || !isAuthenticated) {
    return null;
  }

  return <Navigation />;
}
