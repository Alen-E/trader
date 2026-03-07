/**
 * Custom hooks for dashboard API queries
 */

import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { dashboardApi } from '@/lib/api-client';

/**
 * Hook to fetch dashboard overview
 */
export const useDashboardOverview = () => {
  return useQuery({
    queryKey: ['dashboard', 'overview'],
    queryFn: dashboardApi.getOverview,
    refetchInterval: 10000, // Refetch every 10 seconds
    staleTime: 5000, // Data is fresh for 5 seconds
  });
};

/**
 * Hook to fetch positions
 */
export const usePositions = (strategyId?: string) => {
  return useQuery({
    queryKey: ['positions', strategyId],
    queryFn: () => dashboardApi.getPositions(strategyId),
    refetchInterval: 15000,
    staleTime: 5000,
  });
};

/**
 * Hook to fetch strategies
 */
export const useStrategies = (enabledOnly?: boolean) => {
  return useQuery({
    queryKey: ['strategies', { enabledOnly }],
    queryFn: () => dashboardApi.getStrategies(enabledOnly),
    refetchInterval: 10000,
    staleTime: 5000,
  });
};

/**
 * Hook to fetch trades
 */
export const useTrades = (
  skip: number = 0,
  limit: number = 50,
  filters?: {
    strategyId?: string;
    symbol?: string;
    status?: 'OPEN' | 'CLOSED' | 'CANCELLED';
  }
) => {
  return useQuery({
    queryKey: ['trades', { skip, limit, ...filters }],
    queryFn: () => dashboardApi.getTrades(skip, limit, filters),
    staleTime: 10000,
  });
};

/**
 * Hook to fetch risk metrics
 */
export const useRiskMetrics = () => {
  return useQuery({
    queryKey: ['risk', 'metrics'],
    queryFn: dashboardApi.getRiskMetrics,
    refetchInterval: 5000, // Refetch every 5 seconds (more frequent for risk)
    staleTime: 2000,
  });
};

/**
 * Hook to toggle strategy
 */
export const useToggleStrategy = () => {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: ({ strategyId, enabled }: { strategyId: string; enabled: boolean }) =>
      dashboardApi.toggleStrategy(strategyId, enabled),
    onSuccess: () => {
      // Invalidate strategies query to refresh data
      queryClient.invalidateQueries({ queryKey: ['strategies'] });
    },
  });
};

/**
 * Hook to update strategy allocation
 */
export const useUpdateAllocation = () => {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: ({
      strategyId,
      allocationPercent,
    }: {
      strategyId: string;
      allocationPercent: number;
    }) => dashboardApi.updateAllocation(strategyId, allocationPercent),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['strategies'] });
      queryClient.invalidateQueries({ queryKey: ['dashboard'] });
    },
  });
};

/**
 * Hook to update strategy risk profile
 */
export const useUpdateRiskProfile = () => {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: ({
      strategyId,
      riskLevel,
    }: {
      strategyId: string;
      riskLevel: 'LOW' | 'MEDIUM' | 'HIGH';
    }) => dashboardApi.updateRiskProfile(strategyId, riskLevel),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['strategies'] });
    },
  });
};

/**
 * Hook to toggle strategy AI
 */
export const useToggleStrategyAI = () => {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: ({
      strategyId,
      aiEnabled,
    }: {
      strategyId: string;
      aiEnabled: boolean;
    }) => dashboardApi.toggleStrategyAI(strategyId, aiEnabled),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['strategies'] });
    },
  });
};
