'use client';

import React, { useEffect, useState } from 'react';
import { apiService } from '@/lib/api';
import { useStore, useWalletStore } from '@/lib/store';
import TradeForm from '@/components/dashboard/TradeForm';
import TradesList from '@/components/dashboard/TradesList';
import { MLSignalCard } from '@/components/dashboard/MLSignalCard';
import { Header } from '@/components/dashboard/Header';
import { Sidebar } from '@/components/dashboard/Sidebar';

interface TradeFormData {
  symbol: string;
  side: 'BUY' | 'SELL';
  quantity: number;
  price: number;
  order_type: 'MARKET' | 'LIMIT';
  stop_loss?: number;
  take_profit?: number;
}

export default function TradingPage() {
  const { user } = useStore();
  const { wallet } = useWalletStore();
  const [trades, setTrades] = useState<any[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [successMessage, setSuccessMessage] = useState<string | null>(null);
  const [executeLoading, setExecuteLoading] = useState(false);
  const [tradeLimit] = useState(3); // Max 3 trades per day
  const tradesUsedToday = user?.total_trades_today || 0;
  const canTrade = tradesUsedToday < tradeLimit;

  useEffect(() => {
    fetchTrades();
  }, []);

  useEffect(() => {
    if (successMessage) {
      const timer = setTimeout(() => setSuccessMessage(null), 5000);
      return () => clearTimeout(timer);
    }
  }, [successMessage]);

  const fetchTrades = async () => {
    try {
      setIsLoading(true);
      setError(null);
      const response = await apiService.getTrades();
      if (response.data.data?.trades) {
        setTrades(response.data.data.trades);
      }
    } catch (err: any) {
      setError(err.response?.data?.message || 'Failed to load trades');
    } finally {
      setIsLoading(false);
    }
  };

  const handleExecuteTrade = async (data: TradeFormData) => {
    if (!canTrade) {
      setError(`Daily trade limit reached. Max ${tradeLimit} trades per day.`);
      return;
    }

    if ((wallet?.available_balance || 0) < data.price * data.quantity) {
      setError('Insufficient available balance');
      return;
    }

    try {
      setExecuteLoading(true);
      setError(null);
      const response = await apiService.executeTrade(data);
      if (response.data.success) {
        setSuccessMessage(`Trade executed successfully - Order ID: ${response.data.data?.trade_id}`);
        await fetchTrades();
      }
    } catch (err: any) {
      setError(err.response?.data?.message || 'Trade execution failed');
    } finally {
      setExecuteLoading(false);
    }
  };

  return (
    <div className="flex h-screen bg-slate-900">
      <Sidebar />
      <main className="flex-1 overflow-auto">
        <Header />
        <div className="p-8 space-y-6">
          {/* Page Title */}
          <div>
            <h1 className="text-4xl font-bold text-slate-50">Trade Execution</h1>
            <p className="text-slate-400 mt-2">Execute buy/sell orders</p>
          </div>

          {/* Trade Limit Warning */}
          <div className={`border rounded-lg p-4 ${
            canTrade
              ? 'bg-emerald-900/30 border-emerald-700'
              : 'bg-red-900/30 border-red-700'
          }`}>
            <p className={`font-semibold ${canTrade ? 'text-emerald-300' : 'text-red-300'}`}>
              Daily Trades: {tradesUsedToday} / {tradeLimit}
            </p>
            {!canTrade && (
              <p className="text-sm text-red-300 mt-1">
                You have reached your daily trade limit. Trades resume tomorrow at 00:00 UTC.
              </p>
            )}
          </div>

          {/* Error Alert */}
          {error && (
            <div className="bg-red-900/30 border border-red-700 rounded-lg p-4 text-red-300">
              <p className="font-semibold">Error</p>
              <p className="text-sm">{error}</p>
            </div>
          )}

          {/* Success Alert */}
          {successMessage && (
            <div className="bg-emerald-900/30 border border-emerald-700 rounded-lg p-4 text-emerald-300">
              <p className="font-semibold">Success</p>
              <p className="text-sm">{successMessage}</p>
            </div>
          )}

          {/* Main Grid */}
          <div className="grid grid-cols-1 lg:grid-cols-4 gap-6">
            {/* Trade Form */}
            <div className="lg:col-span-1">
              <TradeForm
                onSubmit={handleExecuteTrade}
                isLoading={executeLoading}
                disabled={!canTrade}
                availableBalance={wallet?.available_balance || 0}
              />
            </div>

            {/* ML Signal */}
            <div className="lg:col-span-1">
              <MLSignalCard symbol="BTC/USD" />
            </div>

            {/* Active Trades */}
            <div className="lg:col-span-2">
              <TradesList trades={trades} isLoading={isLoading} onRefresh={fetchTrades} />
            </div>
          </div>

          {/* Quick Start Guide */}
          <div className="bg-slate-800 border border-slate-700 rounded-lg p-6">
            <h3 className="text-lg font-semibold text-slate-50 mb-4">Quick Guide</h3>
            <ul className="space-y-2 text-slate-300 text-sm">
              <li>• <strong>Market Order</strong>: Executes immediately at current market price</li>
              <li>• <strong>Limit Order</strong>: Executes only when price reaches your specified level</li>
              <li>• <strong>Stop Loss</strong>: Automatically closes position if price drops below this level</li>
              <li>• <strong>Take Profit</strong>: Automatically closes position if price rises above this level</li>
              <li>• <strong>Daily Limit</strong>: {tradeLimit} trades maximum per calendar day</li>
              <li>• <strong>Position Size</strong>: Quantity must not exceed available balance</li>
            </ul>
          </div>
        </div>
      </main>
    </div>
  );
}
