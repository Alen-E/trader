import React, { useEffect, useState } from 'react';
import { apiService } from '@/lib/api';

interface Transaction {
  transaction_id: string;
  type: 'DEPOSIT' | 'WITHDRAWAL' | 'TRADE' | 'FEE';
  amount: number;
  balance_after: number;
  status: 'PENDING' | 'COMPLETED' | 'FAILED';
  description: string;
  created_at: string;
}

export default function TransactionHistory() {
  const [transactions, setTransactions] = useState<Transaction[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    fetchTransactions();
  }, []);

  const fetchTransactions = async () => {
    try {
      setIsLoading(true);
      setError(null);
      const response = await apiService.getTransactionHistory();
      if (response.data.data?.transactions) {
        setTransactions(response.data.data.transactions);
      }
    } catch (err: any) {
      setError(err.message || 'Failed to load transactions');
    } finally {
      setIsLoading(false);
    }
  };

  const getTransactionIcon = (type: string) => {
    switch (type) {
      case 'DEPOSIT':
        return '↓';
      case 'WITHDRAWAL':
        return '↑';
      case 'TRADE':
        return '⟷';
      case 'FEE':
        return '▼';
      default:
        return '•';
    }
  };

  const getTransactionColor = (type: string) => {
    switch (type) {
      case 'DEPOSIT':
        return 'text-emerald-400 bg-emerald-900/20';
      case 'WITHDRAWAL':
        return 'text-blue-400 bg-blue-900/20';
      case 'TRADE':
        return 'text-purple-400 bg-purple-900/20';
      case 'FEE':
        return 'text-red-400 bg-red-900/20';
      default:
        return 'text-slate-400 bg-slate-900/20';
    }
  };

  const getStatusBadgeColor = (status: string) => {
    switch (status) {
      case 'COMPLETED':
        return 'bg-emerald-900/30 text-emerald-300 border-emerald-700';
      case 'PENDING':
        return 'bg-yellow-900/30 text-yellow-300 border-yellow-700';
      case 'FAILED':
        return 'bg-red-900/30 text-red-300 border-red-700';
      default:
        return 'bg-slate-900/30 text-slate-300 border-slate-700';
    }
  };

  if (isLoading) {
    return (
      <div className="space-y-4">
        {[1, 2, 3].map((i) => (
          <div key={i} className="h-20 bg-slate-700 rounded-lg animate-pulse" />
        ))}
      </div>
    );
  }

  if (error) {
    return (
      <div className="bg-red-900/30 border border-red-700 rounded-lg p-4 text-red-300">
        <p className="font-semibold">Error loading transactions</p>
        <p className="text-sm">{error}</p>
      </div>
    );
  }

  if (transactions.length === 0) {
    return (
      <div className="bg-slate-800 border border-slate-700 rounded-lg p-12 text-center">
        <p className="text-slate-400">No transactions yet</p>
      </div>
    );
  }

  return (
    <div className="space-y-3">
      {transactions.map((tx) => (
        <div
          key={tx.transaction_id}
          className="bg-slate-800 border border-slate-700 rounded-lg p-4 hover:border-slate-600 transition-colors"
        >
          <div className="flex items-center justify-between gap-4">
            {/* Left Side - Icon, Type, Description */}
            <div className="flex items-center gap-4 flex-1 min-w-0">
              <div className={`w-12 h-12 rounded-lg flex items-center justify-center text-xl font-bold ${getTransactionColor(tx.type)}`}>
                {getTransactionIcon(tx.type)}
              </div>
              <div className="flex-1 min-w-0">
                <p className="font-semibold text-slate-50 truncate">
                  {tx.type.charAt(0) + tx.type.slice(1).toLowerCase()}
                </p>
                <p className="text-xs text-slate-400 truncate">{tx.description}</p>
                <p className="text-xs text-slate-500 mt-1">
                  {new Date(tx.created_at).toLocaleDateString()} {new Date(tx.created_at).toLocaleTimeString()}
                </p>
              </div>
            </div>

            {/* Right Side - Amount, Status */}
            <div className="text-right flex-shrink-0">
              <p className={`text-lg font-bold mb-2 ${tx.type === 'WITHDRAWAL' || tx.type === 'FEE' ? 'text-red-400' : 'text-emerald-400'}`}>
                {tx.type === 'WITHDRAWAL' || tx.type === 'FEE' ? '-' : '+'}${Math.abs(tx.amount).toFixed(2)}
              </p>
              <span className={`inline-block px-2 py-1 rounded text-xs font-medium border ${getStatusBadgeColor(tx.status)}`}>
                {tx.status}
              </span>
            </div>
          </div>

          {/* Balance After */}
          <div className="mt-3 pt-3 border-t border-slate-700">
            <p className="text-xs text-slate-400">
              Balance after: <span className="text-slate-300 font-medium">${tx.balance_after.toFixed(2)}</span>
            </p>
          </div>
        </div>
      ))}
    </div>
  );
}
