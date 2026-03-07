'use client';

import React, { useEffect, useState } from 'react';
import { apiService } from '@/lib/api';
import { useStore } from '@/lib/store';
import { Header } from '@/components/dashboard/Header';
import { Sidebar } from '@/components/dashboard/Sidebar';
import { Check } from 'lucide-react';

interface SubscriptionPlan {
  tier: string;
  name: string;
  price: number;
  billing_period: string;
  max_trades_per_day: number;
  features: string[];
}

const SUBSCRIPTION_PLANS: SubscriptionPlan[] = [
  {
    tier: 'FREE',
    name: 'Free',
    price: 0,
    billing_period: 'MONTHLY',
    max_trades_per_day: 1,
    features: [
      '1 trade per day',
      'Basic dashboard',
      'Trade history',
      'Email support',
      'Risk metrics',
    ],
  },
  {
    tier: 'PRO',
    name: 'Professional',
    price: 9.99,
    billing_period: 'MONTHLY',
    max_trades_per_day: 10,
    features: [
      '10 trades per day',
      'Advanced dashboard',
      'Real-time data',
      'Priority support',
      'Risk management tools',
      'API access',
      'Advanced analytics',
    ],
  },
  {
    tier: 'PREMIUM',
    name: 'Premium',
    price: 29.99,
    billing_period: 'MONTHLY',
    max_trades_per_day: 100,
    features: [
      'Unlimited trades',
      'Premium dashboard',
      'Real-time data',
      '24/7 support',
      'Advanced risk management',
      'Full API access',
      'Machine learning signals',
      'Custom strategies',
      'Dedicated account manager',
    ],
  },
];

export default function SubscriptionPage() {
  const { user } = useStore();
  const [currentPlan, setCurrentPlan] = useState<string>(user?.subscription_tier || 'FREE');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [success, setSuccess] = useState<string | null>(null);

  const handleUpgrade = async (tier: string) => {
    if (tier === currentPlan) {
      setError('You are already on this plan');
      return;
    }

    try {
      setLoading(true);
      setError(null);
      // Call API to upgrade subscription
      // const response = await apiService.upgradeSubscription(tier);
      // For now, just show success message
      setSuccess(`Successfully upgraded to ${tier} plan`);
      setCurrentPlan(tier);
      setTimeout(() => setSuccess(null), 5000);
    } catch (err: any) {
      setError(err.message || 'Failed to upgrade subscription');
    } finally {
      setLoading(false);
    }
  };

  const handleDowngrade = async (tier: string) => {
    if (!window.confirm('Are you sure you want to downgrade? This will reduce your trading limits.')) {
      return;
    }

    try {
      setLoading(true);
      setError(null);
      // Call API to downgrade subscription
      // const response = await apiService.downgradeSubscription(tier);
      setSuccess(`Successfully downgraded to ${tier} plan`);
      setCurrentPlan(tier);
      setTimeout(() => setSuccess(null), 5000);
    } catch (err: any) {
      setError(err.message || 'Failed to downgrade subscription');
    } finally {
      setLoading(false);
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
            <h1 className="text-4xl font-bold text-slate-50">Subscription Plans</h1>
            <p className="text-slate-400 mt-2">Choose the plan that fits your trading needs</p>
          </div>

          {/* Current Plan */}
          <div className="bg-emerald-900/30 border border-emerald-700 rounded-lg p-4">
            <p className="text-emerald-300 font-semibold">
              Current Plan: <span className="text-lg">{currentPlan}</span>
            </p>
          </div>

          {/* Error Alert */}
          {error && (
            <div className="bg-red-900/30 border border-red-700 rounded-lg p-4 text-red-300">
              <p className="font-semibold">Error</p>
              <p className="text-sm">{error}</p>
            </div>
          )}

          {/* Success Alert */}
          {success && (
            <div className="bg-emerald-900/30 border border-emerald-700 rounded-lg p-4 text-emerald-300">
              <p className="font-semibold">Success</p>
              <p className="text-sm">{success}</p>
            </div>
          )}

          {/* Subscription Plans Grid */}
          <div className="grid grid-cols-1 md:grid-cols-3 gap-8">
            {SUBSCRIPTION_PLANS.map((plan) => {
              const isCurrent = plan.tier === currentPlan;
              return (
                <div
                  key={plan.tier}
                  className={`rounded-lg border transition-all ${
                    isCurrent
                      ? 'border-emerald-500 bg-slate-800/50 shadow-lg shadow-emerald-500/20'
                      : 'border-slate-700 bg-slate-800 hover:border-slate-600'
                  }`}
                >
                  {isCurrent && (
                    <div className="bg-emerald-500 text-white px-4 py-2 font-semibold text-center">
                      Current Plan
                    </div>
                  )}

                  <div className="p-8 space-y-6">
                    {/* Plan Name */}
                    <div>
                      <h3 className="text-2xl font-bold text-slate-50">{plan.name}</h3>
                      <div className="mt-2">
                        <span className="text-4xl font-bold text-emerald-400">
                          ${plan.price}
                        </span>
                        <span className="text-slate-400 ml-2">/ month</span>
                      </div>
                    </div>

                    {/* Key Metric */}
                    <div className="bg-slate-700/50 rounded-lg p-4">
                      <p className="text-slate-400 text-sm">Max Trades Per Day</p>
                      <p className="text-3xl font-bold text-emerald-400 mt-1">
                        {plan.max_trades_per_day === 100 ? '∞' : plan.max_trades_per_day}
                      </p>
                    </div>

                    {/* Features */}
                    <div className="space-y-3">
                      {plan.features.map((feature, index) => (
                        <div key={index} className="flex items-start gap-3">
                          <Check className="w-5 h-5 text-emerald-400 flex-shrink-0 mt-0.5" />
                          <span className="text-slate-300">{feature}</span>
                        </div>
                      ))}
                    </div>

                    {/* Action Button */}
                    <button
                      onClick={() => {
                        if (isCurrent) {
                          // Do nothing for current plan
                        } else if (['PRO', 'PREMIUM'].includes(plan.tier)) {
                          // Upgrade
                          handleUpgrade(plan.tier);
                        } else {
                          // Downgrade
                          handleDowngrade(plan.tier);
                        }
                      }}
                      disabled={loading || isCurrent}
                      className={`w-full py-3 rounded-lg font-semibold transition-colors ${
                        isCurrent
                          ? 'bg-slate-700 text-slate-400 cursor-default'
                          : plan.price > 0
                          ? 'bg-emerald-600 hover:bg-emerald-700 text-white'
                          : 'border border-slate-600 text-slate-300 hover:border-slate-500'
                      }`}
                    >
                      {isCurrent ? 'Current Plan' : plan.price > 0 ? 'Upgrade' : 'Switch to Free'}
                    </button>
                  </div>
                </div>
              );
            })}
          </div>

          {/* FAQ Section */}
          <div className="bg-slate-800 border border-slate-700 rounded-lg p-8 space-y-6">
            <h2 className="text-2xl font-bold text-slate-50">Frequently Asked Questions</h2>

            <div className="space-y-4">
              <div>
                <h4 className="font-semibold text-slate-50 mb-2">Can I change my plan anytime?</h4>
                <p className="text-slate-400">
                  Yes, you can upgrade or downgrade your plan at any time. Changes take effect immediately.
                </p>
              </div>

              <div>
                <h4 className="font-semibold text-slate-50 mb-2">What happens if I exceed my daily trade limit?</h4>
                <p className="text-slate-400">
                  Your trades will be blocked once you reach the daily limit for your plan. The limit resets at 00:00 UTC each day.
                </p>
              </div>

              <div>
                <h4 className="font-semibold text-slate-50 mb-2">Do you offer refunds?</h4>
                <p className="text-slate-400">
                  We offer a 14-day money-back guarantee. Contact support if you'd like a refund.
                </p>
              </div>

              <div>
                <h4 className="font-semibold text-slate-50 mb-2">Are there any setup fees?</h4>
                <p className="text-slate-400">
                  No, there are no setup fees or hidden charges. You only pay the displayed monthly price.
                </p>
              </div>
            </div>
          </div>

          {/* Support Section */}
          <div className="bg-slate-800 border border-slate-700 rounded-lg p-8 text-center">
            <h3 className="text-xl font-semibold text-slate-50 mb-2">Need help choosing?</h3>
            <p className="text-slate-400 mb-4">Our support team is here to help you find the perfect plan.</p>
            <button className="bg-emerald-600 hover:bg-emerald-700 text-white px-6 py-2 rounded-lg font-medium">
              Contact Support
            </button>
          </div>
        </div>
      </main>
    </div>
  );
}
