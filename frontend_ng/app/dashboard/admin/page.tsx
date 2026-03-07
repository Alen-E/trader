'use client';

import { useEffect, useState } from 'react';
import { AdminRoute } from '@/lib/protected-route';

interface AdminStats {
  total_users: number;
  active_users_today: number;
  total_volume: number;
  pending_support_tickets: number;
  system_health: number;
  database_size: string;
}

interface SystemService {
  name: string;
  status: 'healthy' | 'degraded' | 'offline';
  uptime: string;
  response_time: number;
  error_rate: number;
}

function AdminPanelContent() {
  const [stats, setStats] = useState<AdminStats | null>(null);
  const [services, setServices] = useState<SystemService[]>([]);
  const [activeTab, setActiveTab] = useState<'dashboard' | 'users' | 'trades' | 'system'>('dashboard');
  const [isLoading, setIsLoading] = useState(true);

  useEffect(() => {
    fetchAdminData();
  }, []);

  const fetchAdminData = async () => {
    try {
      setIsLoading(true);
      setStats({
        total_users: 1250,
        active_users_today: 385,
        total_volume: 2500000,
        pending_support_tickets: 12,
        system_health: 99.8,
        database_size: '2.3 GB',
      });

      setServices([
        { name: 'API Gateway', status: 'healthy', uptime: '99.9%', response_time: 45, error_rate: 0.01 },
        { name: 'Auth Service', status: 'healthy', uptime: '99.99%', response_time: 32, error_rate: 0 },
      ]);
    } finally {
      setIsLoading(false);
    }
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-3xl font-bold">Admin Dashboard</h1>
        <p className="text-muted-foreground">System monitoring</p>
      </div>

      <div className="flex space-x-4 border-b border-border">
        {['dashboard', 'users', 'trades', 'system'].map((tab) => (
          <button
            key={tab}
            onClick={() => setActiveTab(tab as any)}
            className={`px-4 py-3 font-medium ${
              activeTab === tab ? 'text-accent border-b-2 border-accent' : 'text-muted-foreground'
            }`}
          >
            {tab.charAt(0).toUpperCase() + tab.slice(1)}
          </button>
        ))}
      </div>

      {activeTab === 'dashboard' && stats && (
        <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
          {[
            { label: 'Total Users', value: stats.total_users },
            { label: 'Active Today', value: stats.active_users_today },
            { label: 'System Health', value: `${stats.system_health}%` },
            { label: 'Support Tickets', value: stats.pending_support_tickets },
          ].map((metric, i) => (
            <div key={i} className="trading-card">
              <p className="text-sm text-muted-foreground">{metric.label}</p>
              <p className="text-3xl font-bold mt-2">{metric.value}</p>
            </div>
          ))}
        </div>
      )}

      {activeTab === 'system' && (
        <div className="space-y-4">
          {services.map((service) => (
            <div key={service.name} className="trading-card">
              <div className="flex justify-between items-center">
                <div>
                  <p className="font-medium">{service.name}</p>
                  <p className="text-sm text-muted-foreground">{service.uptime} uptime</p>
                </div>
                <span className={`px-3 py-1 rounded text-sm ${service.status === 'healthy' ? 'bg-green-100 text-green-800' : 'bg-yellow-100 text-yellow-800'}`}>
                  {service.status}
                </span>
              </div>
            </div>
          ))}
        </div>
      )}

      {(activeTab === 'users' || activeTab === 'trades') && (
        <div className="trading-card">
          <p className="text-muted-foreground">Coming soon</p>
        </div>
      )}
    </div>
  );
}

export default function AdminPanel() {
  return (
    <AdminRoute>
      <AdminPanelContent />
    </AdminRoute>
  );
}
