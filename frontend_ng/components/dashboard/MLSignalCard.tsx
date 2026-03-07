'use client';

import React, { useEffect, useState } from 'react';
import { apiService } from '@/lib/api';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import {
  TrendingUp,
  TrendingDown,
  Pause,
  AlertCircle,
  Zap,
  Target,
  Shield,
} from 'lucide-react';
import { toast } from 'sonner';

interface MLSignal {
  intent_id: string;
  signal_type: 'LONG' | 'SHORT' | 'HOLD' | 'NO_TRADE';
  signal_strength: number;
  confidence: number;
  regime: string;
  regime_confidence: number;
  entry_reasons: string[];
  suggested_entry_price: number;
  suggested_stop_loss: number;
  suggested_take_profit: number;
  max_hold_duration_seconds: number;
  processing_time_ms: number;
}

interface MLSignalCardProps {
  symbol: string;
  onSignalReceived?: (signal: MLSignal) => void;
}

/**
 * ML Signal Display Card
 * Shows trading signals from the ML/Strategy service
 * Displays confidence, signal strength, regime, and entry/exit suggestions
 */
export function MLSignalCard({ symbol, onSignalReceived }: MLSignalCardProps) {
  const [signal, setSignal] = useState<MLSignal | null>(null);
  const [loading, setLoading] = useState(false);
  const [nextRefresh, setNextRefresh] = useState<number>(0);

  const fetchSignal = async () => {
    if (loading) return;

    setLoading(true);
    try {
      const response = await apiService.generateSignal(symbol, {
        // In real scenario, this would be actual market data from feature service
        // For now, using mock data that backend will populate
        timestamp: new Date().toISOString(),
        exchange: 'coinbase',
        features: {
          sma_50: 50123.45,
          sma_200: 49856.10,
          ema_20: 50234.56,
          adx: 28.5,
          rsi_14: 55.2,
          macd: 145.5,
          macd_signal: 140.2,
          atr_14: 250.75,
          volume_24h: 1500000000,
        },
      });

      if (response.data) {
        const signalData = response.data.data || response.data;
        setSignal(signalData as MLSignal);
        onSignalReceived?.(signalData as MLSignal);
        
        // Cooldown before next refresh
        setNextRefresh(Date.now() + 5000); // 5 second cooldown
      }
    } catch (error) {
      toast.error('Failed to fetch ML signal');
    } finally {
      setLoading(false);
    }
  };

  const getSignalColor = (type: string) => {
    switch (type) {
      case 'LONG':
        return 'text-emerald-500 bg-emerald-950';
      case 'SHORT':
        return 'text-red-500 bg-red-950';
      case 'HOLD':
        return 'text-yellow-500 bg-yellow-950';
      case 'NO_TRADE':
        return 'text-slate-500 bg-slate-800';
      default:
        return 'text-slate-400 bg-slate-800';
    }
  };

  const getRegimeColor = (regime: string) => {
    if (regime.includes('UP')) return 'text-emerald-400';
    if (regime.includes('DOWN')) return 'text-red-400';
    return 'text-slate-400';
  };

  const getConfidenceBg = (confidence: number) => {
    if (confidence >= 0.8) return 'bg-emerald-900';
    if (confidence >= 0.6) return 'bg-yellow-900';
    return 'bg-red-900';
  };

  const getSignalIcon = (type: string) => {
    switch (type) {
      case 'LONG':
        return <TrendingUp className="w-5 h-5 text-emerald-500" />;
      case 'SHORT':
        return <TrendingDown className="w-5 h-5 text-red-500" />;
      case 'HOLD':
        return <Pause className="w-5 h-5 text-yellow-500" />;
      default:
        return <AlertCircle className="w-5 h-5 text-slate-500" />;
    }
  };

  const isRefreshDisabled = Date.now() < nextRefresh;

  return (
    <Card className="bg-gradient-to-br from-slate-900 to-slate-800 border-slate-700">
      <CardHeader>
        <div className="flex items-center justify-between">
          <div>
            <CardTitle className="text-lg">ML Trading Signal</CardTitle>
            <CardDescription>{symbol}</CardDescription>
          </div>
          <button
            onClick={fetchSignal}
            disabled={loading || isRefreshDisabled}
            className="px-3 py-1.5 bg-slate-700 hover:bg-slate-600 disabled:opacity-50 disabled:cursor-not-allowed rounded text-sm text-slate-200 transition"
          >
            {loading ? 'Loading...' : 'Refresh Signal'}
          </button>
        </div>
      </CardHeader>

      <CardContent className="space-y-4">
        {!signal ? (
          <div className="text-center py-8 text-slate-400">
            <Zap className="w-12 h-12 mx-auto mb-2 opacity-50" />
            <p>Click refresh to generate trading signal</p>
          </div>
        ) : (
          <>
            {/* Signal Type Badge */}
            <div className={`p-3 rounded-lg font-semibold ${getSignalColor(signal.signal_type)} flex items-center gap-2`}>
              {getSignalIcon(signal.signal_type)}
              {signal.signal_type}
            </div>

            {/* Confidence and Signal Strength Bars */}
            <div className="grid grid-cols-2 gap-3">
              <div>
                <div className="text-sm text-slate-400 mb-1">Confidence</div>
                <div className="flex items-center gap-2">
                  <div className="flex-1 bg-slate-700 rounded-full h-2 overflow-hidden">
                    <div
                      className={`h-full transition-all ${getConfidenceBg(signal.confidence)}`}
                      style={{ width: `${signal.confidence * 100}%` }}
                    />
                  </div>
                  <span className="text-sm font-semibold text-slate-200 w-10">
                    {(signal.confidence * 100).toFixed(0)}%
                  </span>
                </div>
              </div>

              <div>
                <div className="text-sm text-slate-400 mb-1">Signal Strength</div>
                <div className="flex items-center gap-2">
                  <div className="flex-1 bg-slate-700 rounded-full h-2 overflow-hidden">
                    <div
                      className="h-full bg-blue-700 transition-all"
                      style={{ width: `${signal.signal_strength * 100}%` }}
                    />
                  </div>
                  <span className="text-sm font-semibold text-slate-200 w-10">
                    {(signal.signal_strength * 100).toFixed(0)}%
                  </span>
                </div>
              </div>
            </div>

            {/* Regime */}
            <div className="p-3 bg-slate-700 rounded-lg">
              <div className="text-sm text-slate-400 mb-1">Market Regime</div>
              <div className="flex items-center justify-between">
                <span className={`font-semibold ${getRegimeColor(signal.regime)}`}>
                  {signal.regime}
                </span>
                <span className="text-sm text-slate-300">
                  {(signal.regime_confidence * 100).toFixed(0)}% confident
                </span>
              </div>
            </div>

            {/* Entry Reasons */}
            <div>
              <div className="text-sm text-slate-400 mb-2 flex items-center gap-1">
                <Zap className="w-4 h-4" />
                Entry Reasons
              </div>
              <div className="space-y-1 text-sm">
                {signal.entry_reasons.map((reason, idx) => (
                  <div key={idx} className="text-slate-300 flex items-start gap-2">
                    <span className="text-emerald-500 mt-0.5">✓</span>
                    <span>{reason}</span>
                  </div>
                ))}
              </div>
            </div>

            {/* Price Targets */}
            <div className="grid grid-cols-3 gap-2 p-3 bg-slate-700 rounded-lg">
              <div>
                <div className="text-xs text-slate-400 mb-1">Entry</div>
                <div className="font-semibold text-slate-200">
                  ${signal.suggested_entry_price.toFixed(2)}
                </div>
              </div>
              <div>
                <div className="text-xs text-slate-400 mb-1">Stop Loss</div>
                <div className="font-semibold text-red-400">
                  ${signal.suggested_stop_loss.toFixed(2)}
                </div>
              </div>
              <div>
                <div className="text-xs text-slate-400 mb-1">Take Profit</div>
                <div className="font-semibold text-emerald-400">
                  ${signal.suggested_take_profit.toFixed(2)}
                </div>
              </div>
            </div>

            {/* Max Hold Duration */}
            <div className="p-2 bg-slate-700 rounded-lg text-sm">
              <div className="text-slate-400">
                Max Hold Duration: {Math.round(signal.max_hold_duration_seconds / 3600)} hours
              </div>
              <div className="text-slate-400 text-xs mt-1">
                Processing: {signal.processing_time_ms}ms
              </div>
            </div>

            {/* Warning: No Trade */}
            {signal.signal_type === 'NO_TRADE' && (
              <div className="p-3 bg-yellow-900 border border-yellow-700 rounded-lg flex items-start gap-2">
                <AlertCircle className="w-5 h-5 text-yellow-500 mt-0.5 flex-shrink-0" />
                <div>
                  <div className="font-semibold text-yellow-200">Trading Paused</div>
                  <div className="text-sm text-yellow-300">
                    Current market conditions don't meet signal criteria
                  </div>
                </div>
              </div>
            )}
          </>
        )}
      </CardContent>
    </Card>
  );
}
