'use client';

import { Wallet } from '@/lib/types';

interface BalanceCardProps {
  wallet: Wallet | null;
}

export default function BalanceCard({ wallet }: BalanceCardProps) {
  return (
    <div className="trading-card">
      <div className="text-sm text-muted-foreground mb-2">Total Balance</div>
      <div className="text-3xl font-bold mb-2">
        ${wallet?.balance.toFixed(2) || '0.00'}
      </div>
      <p className="text-sm text-muted-foreground">
        Available: ${wallet?.available_balance.toFixed(2) || '0.00'}
      </p>
    </div>
  );
}
