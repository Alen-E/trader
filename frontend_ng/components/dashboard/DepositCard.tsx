import React, { useState } from 'react';

interface DepositCardProps {
  onSubmit: (data: { amount: number; currency: string }) => void;
  isLoading: boolean;
}

export default function DepositCard({ onSubmit, isLoading }: DepositCardProps) {
  const [amount, setAmount] = useState('');
  const [currency, setCurrency] = useState('USD');

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    if (!amount || parseFloat(amount) <= 0) {
      return;
    }
    onSubmit({ amount: parseFloat(amount), currency });
    setAmount('');
  };

  return (
    <div className="bg-slate-800 border border-slate-700 rounded-lg p-8">
      <h3 className="text-2xl font-bold text-slate-50 mb-6">Deposit Funds</h3>

      <form onSubmit={handleSubmit} className="space-y-6">
        {/* Amount Input */}
        <div>
          <label className="block text-sm font-medium text-slate-300 mb-2">
            Amount
          </label>
          <input
            type="number"
            step="0.01"
            min="0.01"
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

        {/* Payment Methods */}
        <div>
          <label className="block text-sm font-medium text-slate-300 mb-2">
            Payment Method
          </label>
          <div className="space-y-2">
            {['Bank Transfer', 'Credit/Debit Card', 'Crypto'].map((method) => (
              <label key={method} className="flex items-center p-3 border border-slate-600 rounded-lg hover:border-emerald-400 cursor-pointer transition-colors">
                <input type="radio" name="payment-method" value={method} defaultChecked={method === 'Bank Transfer'} className="w-4 h-4" />
                <span className="ml-3 text-slate-300">{method}</span>
              </label>
            ))}
          </div>
        </div>

        {/* Estimated Fee */}
        {amount && (
          <div className="bg-slate-700/30 rounded-lg p-4">
            <div className="flex justify-between mb-2">
              <span className="text-slate-400">Amount</span>
              <span className="text-slate-50">${parseFloat(amount).toFixed(2)}</span>
            </div>
            <div className="flex justify-between border-t border-slate-600 pt-2">
              <span className="text-slate-400">Estimated Fee</span>
              <span className="text-slate-50">${(parseFloat(amount) * 0.01).toFixed(2)}</span>
            </div>
          </div>
        )}

        {/* Submit Button */}
        <button
          type="submit"
          disabled={isLoading || !amount}
          className="w-full bg-emerald-600 hover:bg-emerald-700 disabled:opacity-50 disabled:cursor-not-allowed text-white font-semibold py-3 rounded-lg transition-colors"
        >
          {isLoading ? 'Processing...' : 'Initiate Deposit'}
        </button>

        {/* Info Text */}
        <p className="text-xs text-slate-400 text-center">
          Deposits typically appear in your account within 1-2 business days.
        </p>
      </form>
    </div>
  );
}
