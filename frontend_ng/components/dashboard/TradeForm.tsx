import React, { useState } from 'react';

interface TradeFormProps {
  onSubmit: (data: {
    symbol: string;
    side: 'BUY' | 'SELL';
    quantity: number;
    price: number;
    order_type: 'MARKET' | 'LIMIT';
    stop_loss?: number;
    take_profit?: number;
  }) => void;
  isLoading: boolean;
  disabled: boolean;
  availableBalance: number;
}

const POPULAR_SYMBOLS = ['AAPL', 'MSFT', 'GOOGL', 'AMZN', 'TSLA', 'META', 'NVDA', 'AMD'];

export default function TradeForm({
  onSubmit,
  isLoading,
  disabled,
  availableBalance,
}: TradeFormProps) {
  const [symbol, setSymbol] = useState('');
  const [side, setSide] = useState<'BUY' | 'SELL'>('BUY');
  const [quantity, setQuantity] = useState('');
  const [price, setPrice] = useState('');
  const [orderType, setOrderType] = useState<'MARKET' | 'LIMIT'>('MARKET');
  const [stopLoss, setStopLoss] = useState('');
  const [takeProfit, setTakeProfit] = useState('');
  const [showAdvanced, setShowAdvanced] = useState(false);

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();

    if (!symbol || !quantity || !price) {
      return;
    }

    const totalCost = parseFloat(quantity) * parseFloat(price);
    if (totalCost > availableBalance) {
      return;
    }

    onSubmit({
      symbol: symbol.toUpperCase(),
      side,
      quantity: parseFloat(quantity),
      price: parseFloat(price),
      order_type: orderType,
      stop_loss: stopLoss ? parseFloat(stopLoss) : undefined,
      take_profit: takeProfit ? parseFloat(takeProfit) : undefined,
    });

    // Reset form
    setSymbol('');
    setQuantity('');
    setPrice('');
    setStopLoss('');
    setTakeProfit('');
  };

  const totalCost = quantity && price ? parseFloat(quantity) * parseFloat(price) : 0;
  const hasInsufficientFunds = totalCost > availableBalance;

  return (
    <div className="bg-slate-800 border border-slate-700 rounded-lg p-8">
      <h3 className="text-2xl font-bold text-slate-50 mb-6">Place Trade</h3>

      <form onSubmit={handleSubmit} className="space-y-6">
        {disabled && (
          <div className="bg-red-900/30 border border-red-700 rounded-lg p-4 text-red-300 text-sm">
            <p className="font-semibold">Trading Disabled</p>
            <p>You have reached your daily trade limit.</p>
          </div>
        )}

        {/* Symbol Input */}
        <div>
          <label className="block text-sm font-medium text-slate-300 mb-2">
            Symbol
          </label>
          <div className="relative">
            <input
              type="text"
              value={symbol}
              onChange={(e) => setSymbol(e.target.value.toUpperCase())}
              placeholder="e.g., AAPL"
              className="w-full bg-slate-900 border border-slate-600 rounded-lg px-4 py-3 text-slate-50 focus:outline-none focus:border-emerald-400 uppercase"
              disabled={disabled || isLoading}
              required
            />
          </div>
          {/* Quick Pick Symbols */}
          <div className="flex flex-wrap gap-2 mt-3">
            {POPULAR_SYMBOLS.map((s) => (
              <button
                key={s}
                type="button"
                onClick={() => setSymbol(s)}
                className="text-xs px-3 py-1 rounded bg-slate-700 hover:bg-slate-600 text-slate-300 transition-colors"
              >
                {s}
              </button>
            ))}
          </div>
        </div>

        {/* Side Selection */}
        <div>
          <label className="block text-sm font-medium text-slate-300 mb-2">
            Side
          </label>
          <div className="grid grid-cols-2 gap-3">
            {[
              { value: 'BUY' as const, label: 'Buy', color: 'emerald' },
              { value: 'SELL' as const, label: 'Sell', color: 'red' },
            ].map(({ value, label, color }) => (
              <button
                key={value}
                type="button"
                onClick={() => setSide(value)}
                disabled={disabled || isLoading}
                className={`py-3 rounded-lg font-semibold transition-colors ${
                  side === value
                    ? `bg-${color}-600 text-white`
                    : `border border-slate-600 text-slate-300 hover:border-slate-500`
                }`}
              >
                {label}
              </button>
            ))}
          </div>
        </div>

        {/* Quantity Input */}
        <div>
          <label className="block text-sm font-medium text-slate-300 mb-2">
            Quantity
          </label>
          <input
            type="number"
            step="0.01"
            min="0.01"
            value={quantity}
            onChange={(e) => setQuantity(e.target.value)}
            placeholder="Number of shares"
            className="w-full bg-slate-900 border border-slate-600 rounded-lg px-4 py-3 text-slate-50 focus:outline-none focus:border-emerald-400"
            disabled={disabled || isLoading}
            required
          />
        </div>

        {/* Price Input */}
        <div>
          <label className="block text-sm font-medium text-slate-300 mb-2">
            Price
          </label>
          <input
            type="number"
            step="0.01"
            min="0.01"
            value={price}
            onChange={(e) => setPrice(e.target.value)}
            placeholder="Price per share"
            className="w-full bg-slate-900 border border-slate-600 rounded-lg px-4 py-3 text-slate-50 focus:outline-none focus:border-emerald-400"
            disabled={disabled || isLoading}
            required
          />
        </div>

        {/* Order Type */}
        <div>
          <label className="block text-sm font-medium text-slate-300 mb-2">
            Order Type
          </label>
          <div className="grid grid-cols-2 gap-3">
            {[
              { value: 'MARKET' as const, label: 'Market' },
              { value: 'LIMIT' as const, label: 'Limit' },
            ].map(({ value, label }) => (
              <button
                key={value}
                type="button"
                onClick={() => setOrderType(value)}
                disabled={disabled || isLoading}
                className={`py-3 rounded-lg font-semibold transition-colors ${
                  orderType === value
                    ? 'bg-emerald-600 text-white'
                    : 'border border-slate-600 text-slate-300 hover:border-slate-500'
                }`}
              >
                {label}
              </button>
            ))}
          </div>
        </div>

        {/* Cost Summary */}
        {quantity && price && (
          <div className={`rounded-lg p-4 ${hasInsufficientFunds ? 'bg-red-900/30 border border-red-700' : 'bg-slate-700/30'}`}>
            <div className="space-y-2 text-sm">
              <div className="flex justify-between">
                <span className="text-slate-400">Total Cost</span>
                <span className={`font-semibold ${hasInsufficientFunds ? 'text-red-300' : 'text-slate-50'}`}>
                  ${totalCost.toFixed(2)}
                </span>
              </div>
              <div className="flex justify-between">
                <span className="text-slate-400">Available</span>
                <span className="text-slate-50">${availableBalance.toFixed(2)}</span>
              </div>
              {hasInsufficientFunds && (
                <p className="text-xs text-red-300 mt-2">
                  Insufficient funds. Need ${(totalCost - availableBalance).toFixed(2)} more.
                </p>
              )}
            </div>
          </div>
        )}

        {/* Advanced Options Toggle */}
        <button
          type="button"
          onClick={() => setShowAdvanced(!showAdvanced)}
          className="text-xs text-emerald-400 hover:text-emerald-300 font-medium"
        >
          {showAdvanced ? '▼' : '▶'} Advanced Options
        </button>

        {/* Advanced Options */}
        {showAdvanced && (
          <div className="space-y-4 pt-4 border-t border-slate-700">
            <div>
              <label className="block text-sm font-medium text-slate-300 mb-2">
                Stop Loss
              </label>
              <input
                type="number"
                step="0.01"
                min="0"
                value={stopLoss}
                onChange={(e) => setStopLoss(e.target.value)}
                placeholder="Stop loss price"
                className="w-full bg-slate-900 border border-slate-600 rounded-lg px-4 py-3 text-slate-50 focus:outline-none focus:border-emerald-400"
                disabled={disabled || isLoading}
              />
            </div>
            <div>
              <label className="block text-sm font-medium text-slate-300 mb-2">
                Take Profit
              </label>
              <input
                type="number"
                step="0.01"
                min="0"
                value={takeProfit}
                onChange={(e) => setTakeProfit(e.target.value)}
                placeholder="Take profit price"
                className="w-full bg-slate-900 border border-slate-600 rounded-lg px-4 py-3 text-slate-50 focus:outline-none focus:border-emerald-400"
                disabled={disabled || isLoading}
              />
            </div>
          </div>
        )}

        {/* Submit Button */}
        <button
          type="submit"
          disabled={disabled || isLoading || hasInsufficientFunds || !symbol || !quantity || !price}
          className="w-full bg-emerald-600 hover:bg-emerald-700 disabled:opacity-50 disabled:cursor-not-allowed text-white font-semibold py-3 rounded-lg transition-colors"
        >
          {isLoading ? 'Executing...' : disabled ? 'Trading Disabled' : `Execute ${side}`}
        </button>
      </form>
    </div>
  );
}
