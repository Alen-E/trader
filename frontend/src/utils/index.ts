/**
 * Utility functions for formatting and validation
 */

export const formatCurrency = (value: number): string => {
  return `$${value.toLocaleString('en-US', {
    minimumFractionDigits: 2,
    maximumFractionDigits: 2,
  })}`;
};

export const formatPercent = (value: number, decimals: number = 2): string => {
  return `${value.toFixed(decimals)}%`;
};

export const formatDate = (date: string | Date): string => {
  return new Date(date).toLocaleDateString('en-US', {
    month: 'short',
    day: 'numeric',
    year: 'numeric',
  });
};

export const formatTime = (date: string | Date): string => {
  return new Date(date).toLocaleTimeString('en-US', {
    hour: '2-digit',
    minute: '2-digit',
    second: '2-digit',
  });
};

/**
 * Class name utilities
 */
export const cn = (...classes: (string | boolean | undefined)[]): string => {
  return classes.filter(Boolean).join(' ');
};

/**
 * Permission checking utilities
 */
export const hasPermission = (userRoles: string[], requiredPermissions: string[]): boolean => {
  if (userRoles.includes('ADMIN')) return true;
  return requiredPermissions.some(perm => {
    if (perm === 'view_dashboard') return true; // Default
    if (perm === 'control_strategies') return userRoles.includes('TRADER') || userRoles.includes('ADMIN');
    return false;
  });
};

export const canControlStrategy = (userRoles: string[]): boolean => {
  return userRoles.includes('TRADER') || userRoles.includes('ADMIN');
};

export const canViewRisk = (userRoles: string[]): boolean => {
  return userRoles.includes('ADMIN') || userRoles.includes('TRADER');
};

/**
 * Error handling utilities
 */
export const getErrorMessage = (error: any): string => {
  if (typeof error === 'string') return error;
  if (error?.response?.data?.detail) return error.response.data.detail;
  if (error?.message) return error.message;
  return 'An unexpected error occurred';
};
