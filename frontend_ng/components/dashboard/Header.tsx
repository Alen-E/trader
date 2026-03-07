'use client';

import Link from 'next/link';
import { User } from '@/lib/types';
import { useAuthStore } from '@/lib/store';
import { LogOut, Settings, Bell } from 'lucide-react';

interface DashboardHeaderProps {
  user?: User | null;
}

export default function DashboardHeader({ user: userProp }: DashboardHeaderProps) {
  const { user: storeUser, logout } = useAuthStore();
  const user = userProp || storeUser;

  return (
    <header className="border-b border-border bg-card px-6 py-4">
      <div className="flex items-center justify-between">
        <div>
          <h2 className="text-lg font-semibold">Welcome, {user?.username || 'User'}</h2>
          <p className="text-sm text-muted-foreground">{user?.email || 'user@example.com'}</p>
        </div>

        <div className="flex items-center gap-4">
          {/* Notifications */}
          <button className="p-2 hover:bg-muted rounded-lg transition-colors">
            <Bell className="w-5 h-5" />
          </button>

          {/* Settings */}
          <Link href="/dashboard/settings" className="p-2 hover:bg-muted rounded-lg transition-colors">
            <Settings className="w-5 h-5" />
          </Link>

          {/* Logout */}
          <button
            onClick={() => {
              logout();
              window.location.href = '/';
            }}
            className="p-2 hover:bg-muted rounded-lg transition-colors text-red-600 hover:bg-red-50 dark:hover:bg-red-950"
          >
            <LogOut className="w-5 h-5" />
          </button>
        </div>
      </div>
    </header>
  );
}

export { DashboardHeader as Header };
