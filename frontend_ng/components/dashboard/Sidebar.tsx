'use client';

import Link from 'next/link';
import { usePathname } from 'next/navigation';
import {
  Home,
  Wallet,
  TrendingUp,
  BarChart3,
  Zap,
  Shield,
  LogOut,
  Zap as Crown,
  Settings,
  LayoutDashboard,
  Cpu,
  Activity,
} from 'lucide-react';
import { useStore } from '@/lib/store';

const baseNavItems = [
  { icon: Home, label: 'Dashboard', href: '/dashboard' },
  { icon: Wallet, label: 'Wallet', href: '/dashboard/wallet' },
  { icon: TrendingUp, label: 'Trading', href: '/dashboard/trading' },
  { icon: BarChart3, label: 'History', href: '/dashboard/history' },
  { icon: Cpu, label: 'Strategy Control', href: '/dashboard/strategy-control' },
  { icon: Activity, label: 'Backtest', href: '/dashboard/backtest' },
  { icon: Shield, label: 'Risk', href: '/dashboard/risk' },
  { icon: Crown, label: 'Subscription', href: '/dashboard/subscription' },
  { icon: Settings, label: 'Settings', href: '/dashboard/settings' },
];

const adminNavItem = { icon: LayoutDashboard, label: 'Admin Panel', href: '/dashboard/admin' };

export default function Sidebar() {
  const pathname = usePathname();
  const { logout, user } = useStore();

  return (
    <aside className="w-64 bg-slate-800 border-r border-slate-700 flex flex-col h-full">
      {/* Logo */}
      <div className="p-6 border-b border-slate-700">
        <Link href="/dashboard">
          <h1 className="text-2xl font-bold text-emerald-400 hover:text-emerald-300 transition-colors">
            AI Trader
          </h1>
        </Link>
      </div>

      {/* Navigation */}
      <nav className="flex-1 p-4 space-y-2 overflow-auto">
        {baseNavItems.map((item) => {
          const isActive = pathname === item.href || pathname.startsWith(item.href + '/');
          const Icon = item.icon;

          return (
            <Link
              key={item.href}
              href={item.href}
              className={`flex items-center gap-3 px-4 py-3 rounded-lg transition-colors ${
                isActive
                  ? 'bg-emerald-600 text-white'
                  : 'text-slate-300 hover:bg-slate-700'
              }`}
            >
              <Icon className="w-5 h-5" />
              <span className="font-medium">{item.label}</span>
            </Link>
          );
        })}

        {/* Admin Panel - Only for admins */}
        {user?.is_admin && (
          <>
            <div className="my-4 border-t border-slate-700" />
            {(() => {
              const item = adminNavItem;
              const isActive = pathname === item.href || pathname.startsWith(item.href + '/');
              const Icon = item.icon;

              return (
                <Link
                  href={item.href}
                  className={`flex items-center gap-3 px-4 py-3 rounded-lg transition-colors ${
                    isActive
                      ? 'bg-purple-600 text-white'
                      : 'text-slate-300 hover:bg-slate-700'
                  }`}
                >
                  <Icon className="w-5 h-5" />
                  <span className="font-medium">{item.label}</span>
                </Link>
              );
            })()}
          </>
        )}
      </nav>

      {/* Footer */}
      <div className="border-t border-slate-700 p-4">
        <button
          onClick={() => {
            logout();
            window.location.href = '/login';
          }}
          className="w-full flex items-center gap-3 px-4 py-3 rounded-lg text-red-300 hover:bg-red-900/30 transition-colors font-medium"
        >
          <LogOut className="w-5 h-5" />
          <span>Logout</span>
        </button>
      </div>
    </aside>
  );
}

export { Sidebar };
