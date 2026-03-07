'use client';

import React, { useEffect, useState } from 'react';
import { apiService } from '@/lib/api';
import DepositCard from '@/components/dashboard/DepositCard';
import WithdrawCard from '@/components/dashboard/WithdrawCard';
import TransactionHistory from '@/components/dashboard/TransactionHistory';
import { Header } from '@/components/dashboard/Header';
import { Sidebar } from '@/components/dashboard/Sidebar';
import { useWalletStore } from '@/lib/store';

interface DepositFormData {
  amount: number;
  currency: string;
}

interface WithdrawalFormData {
  amount: number;
  currency: string;
  destination: string;
}

export default function WalletPage() {
  const { wallet } = useWalletStore();
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [activeTab, setActiveTab] = useState<'overview' | 'deposit' | 'withdraw' | 'history'>('overview');
  const [depositLoading, setDepositLoading] = useState(false);
  const [withdrawLoading, setWithdrawLoading] = useState(false);
  const [successMessage, setSuccessMessage] = useState<string | null>(null);

  useEffect(() => {
    fetchWallet();
  }, []);

  useEffect(() => {
    if (successMessage) {
      const timer = setTimeout(() => setSuccessMessage(null), 5000);
      return () => clearTimeout(timer);
    }
  }, [successMessage]);

  const fetchWallet = async () => {
    try {
      setIsLoading(true);
      setError(null);
      // Fetch wallet from store's method
      // The wallet will be updated automatically
    } catch (err: any) {
      setError(err.response?.data?.message || 'Failed to load wallet');
    } finally {
      setIsLoading(false);
    }
  };

  const handleDeposit = async (data: DepositFormData) => {
    try {
      setDepositLoading(true);
      setError(null);
      const response = await apiService.deposit(data.amount, data.currency);
      if (response.data.success) {
        setSuccessMessage(`Deposit of ${data.amount} ${data.currency} initiated successfully`);
        await fetchWallet();
        setActiveTab('history');
      }
    } catch (err: any) {
      setError(err.response?.data?.message || 'Deposit failed');
    } finally {
      setDepositLoading(false);
    }
  };

  const handleWithdraw = async (data: WithdrawalFormData) => {
    try {
      setWithdrawLoading(true);
      setError(null);
      const response = await apiService.withdraw(data.amount, data.currency, data.destination);
      if (response.data.success) {
        setSuccessMessage(`Withdrawal of ${data.amount} ${data.currency} initiated successfully`);
        await fetchWallet();
        setActiveTab('history');
      }
    } catch (err: any) {
      setError(err.response?.data?.message || 'Withdrawal failed');
    } finally {
      setWithdrawLoading(false);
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
            <h1 className="text-4xl font-bold text-slate-50">Wallet</h1>
            <p className="text-slate-400 mt-2">Manage your deposits and withdrawals</p>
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

          {/* Tabs */}
          <div className="flex space-x-4 border-b border-slate-700">
            {['overview', 'deposit', 'withdraw', 'history'].map((tab) => (
              <button
                key={tab}
                onClick={() => setActiveTab(tab as any)}
                className={`px-4 py-3 font-medium transition-colors ${
                  activeTab === tab
                    ? 'text-emerald-400 border-b-2 border-emerald-400'
                    : 'text-slate-400 hover:text-slate-300'
                }`}
              >
                {tab.charAt(0).toUpperCase() + tab.slice(1)}
              </button>
            ))}
          </div>

          {/* Content */}
          <div className="space-y-6">
            {/* Overview Tab */}
            {activeTab === 'overview' && (
              <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
                <div className="bg-slate-800 border border-slate-700 rounded-lg p-6">
                  <p className="text-slate-400 text-sm font-medium">Total Balance</p>
                  {isLoading ? (
                    <div className="h-10 bg-slate-700 rounded mt-2 animate-pulse" />
                  ) : (
                    <p className="text-4xl font-bold text-emerald-400 mt-2">
                      ${wallet?.balance?.toFixed(2) || '0.00'}
                    </p>
                  )}
                  <p className="text-slate-400 text-sm mt-2">{wallet?.currency || 'USD'}</p>
                </div>

                <div className="bg-slate-800 border border-slate-700 rounded-lg p-6">
                  <p className="text-slate-400 text-sm font-medium">Available Balance</p>
                  {isLoading ? (
                    <div className="h-10 bg-slate-700 rounded mt-2 animate-pulse" />
                  ) : (
                    <p className="text-4xl font-bold text-blue-400 mt-2">
                      ${wallet?.available_balance?.toFixed(2) || '0.00'}
                    </p>
                  )}
                  <p className="text-slate-400 text-sm mt-2">Liquid funds</p>
                </div>

                <div className="bg-slate-800 border border-slate-700 rounded-lg p-6">
                  <p className="text-slate-400 text-sm font-medium">Locked Balance</p>
                  {isLoading ? (
                    <div className="h-10 bg-slate-700 rounded mt-2 animate-pulse" />
                  ) : (
                    <p className="text-4xl font-bold text-orange-400 mt-2">
                      ${((wallet?.balance || 0) - (wallet?.available_balance || 0)).toFixed(2)}
                    </p>
                  )}
                  <p className="text-slate-400 text-sm mt-2">In open positions</p>
                </div>

                <div className="bg-slate-800 border border-slate-700 rounded-lg p-6">
                  <p className="text-slate-400 text-sm font-medium">Status</p>
                  {isLoading ? (
                    <div className="h-10 bg-slate-700 rounded mt-2 animate-pulse" />
                  ) : (
                    <div className="flex items-center mt-2">
                      <div className={`w-3 h-3 rounded-full mr-2 ${wallet?.is_frozen ? 'bg-red-500' : 'bg-emerald-500'}`} />
                      <span className="text-lg font-semibold text-slate-300">
                        {wallet?.is_frozen ? 'Frozen' : 'Active'}
                      </span>
                    </div>
                  )}
                </div>
              </div>
            )}

            {/* Deposit Tab */}
            {activeTab === 'deposit' && (
              <DepositCard onSubmit={handleDeposit} isLoading={depositLoading} />
            )}

            {/* Withdraw Tab */}
            {activeTab === 'withdraw' && (
              <WithdrawCard
                onSubmit={handleWithdraw}
                isLoading={withdrawLoading}
                availableBalance={wallet?.available_balance || 0}
              />
            )}

            {/* History Tab */}
            {activeTab === 'history' && (
              <TransactionHistory />
            )}
          </div>
        </div>
      </main>
    </div>
  );
}
