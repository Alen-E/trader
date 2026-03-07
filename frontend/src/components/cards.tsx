/**
 * Dashboard Card Components
 */

import React from 'react';
import { TrendingUp, TrendingDown } from 'lucide-react';

interface OverviewCardProps {
  title: string;
  value: string;
  subtitle?: string;
  subvalue?: string;
  percentage?: string;
  variant?: 'primary' | 'success' | 'danger' | 'secondary';
}

export const OverviewCard: React.FC<OverviewCardProps> = ({
  title,
  value,
  subtitle,
  subvalue,
  percentage,
  variant = 'primary',
}) => {
  const bgColor = {
    primary: 'bg-slate-800 border border-slate-700',
    success: 'bg-slate-800 border border-emerald-700',
    danger: 'bg-slate-800 border border-red-700',
    secondary: 'bg-slate-800 border border-slate-700',
  }[variant];

  const textColor = {
    primary: 'text-emerald-400',
    success: 'text-emerald-400',
    danger: 'text-red-400',
    secondary: 'text-slate-100',
  }[variant];

  const iconColor = {
    primary: 'text-emerald-500',
    success: 'text-emerald-500',
    danger: 'text-red-500',
    secondary: 'text-slate-400',
  }[variant];

  return (
    <div className={`${bgColor} rounded-lg p-6 shadow-lg hover:shadow-xl transition-shadow`}>
      <div className="flex items-center justify-between">
        <div>
          <p className="text-slate-300 text-sm font-medium">{title}</p>
          <p className={`${textColor} text-2xl font-bold mt-1`}>{value}</p>
          {subtitle && (
            <p className="text-slate-400 text-xs mt-2">
              {subtitle}: <span className="font-semibold text-slate-200">{subvalue}</span>
            </p>
          )}
        </div>
        {percentage && (
          <div className={`${iconColor} text-2xl`}>
            {parseFloat(percentage) >= 0 ? (
              <TrendingUp size={24} />
            ) : (
              <TrendingDown size={24} />
            )}
          </div>
        )}
      </div>
      {percentage && (
        <p className={`text-sm mt-2 ${parseFloat(percentage) >= 0 ? 'text-emerald-400' : 'text-red-400'}`}>
          {parseFloat(percentage) >= 0 ? '+' : ''}{percentage}%
        </p>
      )}
    </div>
  );
};

export const SkeletonCard: React.FC = () => {
  return (
    <div className="bg-slate-800 border border-slate-700 rounded-lg p-6 shadow-lg">
      <div className="space-y-3">
        <div className="h-4 bg-slate-700 rounded w-24 animate-pulse"></div>
        <div className="h-8 bg-slate-700 rounded w-32 animate-pulse"></div>
        <div className="h-3 bg-slate-700 rounded w-20 animate-pulse"></div>
      </div>
    </div>
  );
};
