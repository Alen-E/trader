'use client';

import { useEffect, useState } from 'react';
import { apiService } from '@/lib/api';
import { Activity, AlertCircle } from 'lucide-react';

export default function SystemStatus() {
  const [services, setServices] = useState<any[]>([]);
  const [isLoading, setIsLoading] = useState(true);

  useEffect(() => {
    const fetchStatus = async () => {
      try {
        const response = await apiService.getSystemStatus();
        if (response.data?.data) {
          const serviceList = Object.entries(response.data.data).map(([name, data]: any) => ({
            name,
            status: data.status,
          }));
          setServices(serviceList);
        }
      } catch (error) {
        console.error('Failed to fetch service status');
      } finally {
        setIsLoading(false);
      }
    };

    fetchStatus();
    const interval = setInterval(fetchStatus, 60000);
    return () => clearInterval(interval);
  }, []);

  const healthyCount = services.filter((s) => s.status === 'healthy').length;
  const totalCount = services.length;

  return (
    <div className="trading-card">
      <div className="flex items-center gap-2 mb-4">
        <Activity className="w-5 h-5" />
        <h3 className="text-lg font-semibold">System Status</h3>
      </div>

      <div className="mb-4 p-3 bg-muted rounded-lg">
        <p className="text-sm text-muted-foreground">Service Health</p>
        <p className="text-2xl font-bold">
          {healthyCount}/{totalCount}
        </p>
      </div>

      {isLoading ? (
        <p className="text-sm text-muted-foreground text-center py-4">Loading...</p>
      ) : (
        <div className="space-y-2">
          {services.map((service) => (
            <div key={service.name} className="flex items-center justify-between text-sm">
              <span>{service.name}</span>
              <span
                className={`inline-block w-3 h-3 rounded-full ${
                  service.status === 'healthy' ? 'bg-green-500' : 'bg-red-500'
                }`}
              />
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
