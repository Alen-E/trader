import React, { useState } from 'react';

interface WithdrawCardProps {
  onSubmit: (data: { amount: number; currency: string; destination: string }) => void;
  isLoading: boolean;
  availableBalance: number;
}

export default function WithdrawCard({ onSubmit, isLoading, availableBalance }: WithdrawCardProps) {
  const [amount, setAmount] = useState('');
  const [currency, setCurrency] = useState('USD');
  const [destination, setDestination] = useState('');

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    if (!amount || parseFloat(amount) <= 0 || !destination) {
      return;
    }
    if (parseFloat(amount) > availableBalance) {
      return;
    }
    onSubmit({ amount: parseFloat(amount), currency, destination });
    setAmount('');
    setDestination('');
  };

  const handleMaxClick = () => {
    setAmount(availableBalance.toString());
  };

  return (
    <div className="bg-slate-800 border border-slate-700 rounded-lg p-8">
      <h3 className="text-2xl font-bold text-slate-50 mb-6">Withdraw Funds</h3>

      <form onSubmit={handleSubmit} className="space-y-6">
        {/* Available Balance */}
        <div className="bg-slate-700/30 rounded-lg p-4">
          <p className="text-slate-400 text-sm">Available Balance</p>
          <p className="text-3xl font-bold text-emerald-400 mt-2">
            ${availableBalance.toFixed(2)}
          </p>
        </div>

        {/* Amount Input */}
        <div>
          <div className="flex justify-between mb-2">
            <label className="block text-sm font-medium text-slate-300">
              Withdrawal Amount
            </label>
            <button
              type="button"
              onClick={handleMaxClick}
              className="text-xs text-emerald-400 hover:text-emerald-300 font-medium"
            >
              Max
            </button>
          </div>
          <input
            type="number"
            step="0.01"
            min="0.01"
            max={availableBalance}
            value={amount}
            onChange={(e) => setAmount(e.target.value)}
            placeholder="Enter amount"
            className="w-full bg-slate-900 border border-slate-600 rounded-lg px-4 py-3 text-slate-50 focus:outline-none focus:border-emerald-400"
            disabled={isLoading}
            required
          />
        </div>

        {/* Currency Select */}
        <div>
          <label className="block text-sm font-medium text-slate-300 mb-2">
            Currency
          </label>
          <select
            value={currency}
            onChange={(e) => setCurrency(e.target.value)}
            className="w-full bg-slate-900 border border-slate-600 rounded-lg px-4 py-3 text-slate-50 focus:outline-none focus:border-emerald-400"
            disabled={isLoading}
          >
            <option value="USD">USD (US Dollar)</option>
            <option value="EUR">EUR (Euro)</option>
            <option value="GBP">GBP (British Pound)</option>
          </select>
        </div>

        {/* Destination */}
        <div>
          <label className="block text-sm font-medium text-slate-300 mb-2">
            Destination
          </label>
          <input
            type="text"
            value={destination}
            onChange={(e) => setDestination(e.target.value)}
            placeholder="Bank account or wallet address"
            className="w-full bg-slate-900 border border-slate-600 rounded-lg px-4 py-3 text-slate-50 focus:outline-none focus:border-emerald-400"
            disabled={isLoading}
            required
          />
          <p className="text-xs text-slate-400 mt-1">
            Must be a verified withdrawal destination
          </p>
        </div>

        {/* Estimated Fee */}
        {amount && (
          <div className="bg-slate-700/30 rounded-lg p-4">
            <div className="space-y-2">
              <div className="flex justify-between">
                <span className="text-slate-400">Amount</span>
                <span className="text-slate-50">${parseFloat(amount).toFixed(2)}</span>
              </div>
              <div className="flex justify-between">
                <span className="text-slate-400">Withdrawal Fee</span>
                <span className="text-slate-50">${(parseFloat(amount) * 0.005).toFixed(2)}</span>
              </div>
              <div className="border-t border-slate-600 pt-2 flex justify-between">
                <span className="font-semibold text-slate-300">You will receive</span>
                <span className="font-semibold text-emerald-400">
                  ${(parseFloat(amount) * 0.995).toFixed(2)}
                </span>
              </div>
            </div>
          </div>
        )}

        {/* Submit Button */}
        <button
          type="submit"
          disabled={isLoading || !amount || !destination || parseFloat(amount) > availableBalance}
          className="w-full bg-emerald-600 hover:bg-emerald-700 disabled:opacity-50 disabled:cursor-not-allowed text-white font-semibold py-3 rounded-lg transition-colors"
        >
          {isLoading ? 'Processing...' : 'Initiate Withdrawal'}
        </button>

        {/* Info Text */}
        <p className="text-xs text-slate-400 text-center">
          Withdrawals typically appear within 1-5 business days. Your destination must be verified beforehand.
        </p>
      </form>
    </div>
  );
}
