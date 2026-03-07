/**
 * Type definitions for Dashboard API
 */

export type UserRole = 'ADMIN' | 'USER' | 'PREMIUM';

export interface User {
  id: string;
  email: string;
  roles: UserRole[];
  kycVerified: boolean;
}

export interface DashboardOverview {
  total_balance: number;
  available_balance: number;
  unrealized_pnl: number;
  realized_pnl: number;
  fees_paid: number;
  high_water_mark: number;
  last_updated: string;
}

export interface Position {
  symbol: string;
  side: 'LONG' | 'SHORT';
  size: number;
  entry_price: number;
  current_price: number;
  unrealized_pnl: number;
  unrealized_pnl_pct: number;
  strategy_id: string;
  risk_level: 'LOW' | 'MEDIUM' | 'HIGH';
  open_time: string;
}

export interface Strategy {
  strategy_id: string;
  name: string;
  enabled: boolean;
  allocation_percent: number;
  total_trades: number;
  total_pnl: number;
  win_rate: number;
  sharpe_ratio: number;
  max_drawdown: number;
  ai_enabled: boolean;
  last_trade: string;
}

export interface Trade {
  trade_id: string;
  symbol: string;
  side: 'LONG' | 'SHORT';
  entry_price: number;
  exit_price: number | null;
  size: number;
  pnl: number;
  strategy_id: string;
  timestamp: string;
  status: 'OPEN' | 'CLOSED' | 'CANCELLED';
}

export interface RiskMetrics {
  daily_loss_used: number;
  daily_loss_limit: number;
  daily_loss_percentage: number;
  margin_usage_percent: number;
  leverage: number;
  leverage_max: number;
  liquidation_buffer: number;
  liquidation_price: number;
  risk_level: 'LOW' | 'MEDIUM' | 'HIGH' | 'CRITICAL';
  alerts: Alert[];
}

export interface Alert {
  severity: 'INFO' | 'WARNING' | 'CRITICAL';
  message: string;
}
