'use client';

import React, { useEffect, useState } from 'react';
import { useStore } from '@/lib/store';
import { Header } from '@/components/dashboard/Header';
import { Sidebar } from '@/components/dashboard/Sidebar';
import { Eye, EyeOff } from 'lucide-react';

export default function SettingsPage() {
  const { user } = useStore();
  const [activeTab, setActiveTab] = useState<'account' | 'security' | 'notifications' | 'preferences'>('account');
  const [showPassword, setShowPassword] = useState(false);
  const [loading, setLoading] = useState(false);
  const [success, setSuccess] = useState<string | null>(null);

  useEffect(() => {
    if (success) {
      const timer = setTimeout(() => setSuccess(null), 5000);
      return () => clearTimeout(timer);
    }
  }, [success]);

  const handleSaveSettings = async () => {
    setLoading(true);
    try {
      // Simulate API call
      await new Promise((resolve) => setTimeout(resolve, 1000));
      setSuccess('Settings saved successfully');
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
            <h1 className="text-4xl font-bold text-slate-50">Settings</h1>
            <p className="text-slate-400 mt-2">Manage your account and preferences</p>
          </div>

          {/* Success Alert */}
          {success && (
            <div className="bg-emerald-900/30 border border-emerald-700 rounded-lg p-4 text-emerald-300">
              <p className="font-semibold">Success</p>
              <p className="text-sm">{success}</p>
            </div>
          )}

          {/* Tabs */}
          <div className="flex space-x-4 border-b border-slate-700">
            {['account', 'security', 'notifications', 'preferences'].map((tab) => (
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

          {/* Account Settings Tab */}
          {activeTab === 'account' && (
            <div className="bg-slate-800 border border-slate-700 rounded-lg p-8 space-y-6">
              <h2 className="text-2xl font-bold text-slate-50">Account Information</h2>

              {/* Email */}
              <div>
                <label className="block text-sm font-medium text-slate-300 mb-2">
                  Email Address
                </label>
                <input
                  type="email"
                  defaultValue={user?.email || ''}
                  className="w-full bg-slate-900 border border-slate-600 rounded-lg px-4 py-3 text-slate-50 focus:outline-none focus:border-emerald-400"
                  readOnly
                />
                <p className="text-xs text-slate-400 mt-1">
                  Contact support to change your email
                </p>
              </div>

              {/* Username */}
              <div>
                <label className="block text-sm font-medium text-slate-300 mb-2">
                  Username
                </label>
                <input
                  type="text"
                  defaultValue={user?.username || ''}
                  className="w-full bg-slate-900 border border-slate-600 rounded-lg px-4 py-3 text-slate-50 focus:outline-none focus:border-emerald-400"
                  readOnly
                />
              </div>

              {/* Account Type */}
              <div>
                <label className="block text-sm font-medium text-slate-300 mb-2">
                  Account Type
                </label>
                <input
                  type="text"
                  defaultValue="Individual"
                  className="w-full bg-slate-900 border border-slate-600 rounded-lg px-4 py-3 text-slate-50 focus:outline-none focus:border-emerald-400"
                  readOnly
                />
              </div>

              {/* KYC Status */}
              <div className="bg-emerald-900/30 border border-emerald-700 rounded-lg p-4">
                <p className="text-emerald-300 font-semibold">KYC Status</p>
                <p className="text-sm text-emerald-200 mt-1">
                  ✓ Your identity has been verified
                </p>
              </div>

              <button
                onClick={handleSaveSettings}
                disabled={loading}
                className="bg-emerald-600 hover:bg-emerald-700 disabled:opacity-50 text-white px-6 py-3 rounded-lg font-medium transition-colors"
              >
                {loading ? 'Saving...' : 'Save Changes'}
              </button>
            </div>
          )}

          {/* Security Settings Tab */}
          {activeTab === 'security' && (
            <div className="bg-slate-800 border border-slate-700 rounded-lg p-8 space-y-6">
              <h2 className="text-2xl font-bold text-slate-50">Security Settings</h2>

              {/* Password */}
              <div>
                <label className="block text-sm font-medium text-slate-300 mb-2">
                  Change Password
                </label>
                <div className="space-y-3">
                  <div className="relative">
                    <input
                      type={showPassword ? 'text' : 'password'}
                      placeholder="Current password"
                      className="w-full bg-slate-900 border border-slate-600 rounded-lg px-4 py-3 text-slate-50 focus:outline-none focus:border-emerald-400"
                    />
                  </div>
                  <div className="relative">
                    <input
                      type={showPassword ? 'text' : 'password'}
                      placeholder="New password"
                      className="w-full bg-slate-900 border border-slate-600 rounded-lg px-4 py-3 text-slate-50 focus:outline-none focus:border-emerald-400"
                    />
                    <button
                      onClick={() => setShowPassword(!showPassword)}
                      className="absolute right-4 top-3 text-slate-400"
                    >
                      {showPassword ? <EyeOff className="w-5 h-5" /> : <Eye className="w-5 h-5" />}
                    </button>
                  </div>
                  <input
                    type="password"
                    placeholder="Confirm new password"
                    className="w-full bg-slate-900 border border-slate-600 rounded-lg px-4 py-3 text-slate-50 focus:outline-none focus:border-emerald-400"
                  />
                </div>
              </div>

              {/* Two Factor Authentication */}
              <div className="bg-slate-700/30 rounded-lg p-4">
                <div className="flex items-center justify-between mb-4">
                  <div>
                    <p className="font-semibold text-slate-50">Two-Factor Authentication</p>
                    <p className="text-sm text-slate-400 mt-1">
                      Add an extra layer of security to your account
                    </p>
                  </div>
                  <div className="px-4 py-2 rounded-lg bg-emerald-600 text-white text-sm font-medium">
                    Enabled
                  </div>
                </div>
              </div>

              {/* Login History */}
              <div>
                <h3 className="text-lg font-semibold text-slate-50 mb-4">Recent Logins</h3>
                <div className="space-y-2">
                  {[
                    { location: 'New York, USA', device: 'Chrome on Windows', time: '2 hours ago' },
                    { location: 'New York, USA', device: 'Safari on macOS', time: '1 day ago' },
                    { location: 'London, UK', device: 'Chrome on Linux', time: '3 days ago' },
                  ].map((login, i) => (
                    <div key={i} className="p-3 rounded-lg bg-slate-700/30 border border-slate-700">
                      <p className="text-sm font-medium text-slate-50">{login.location}</p>
                      <p className="text-xs text-slate-400">{login.device} • {login.time}</p>
                    </div>
                  ))}
                </div>
              </div>

              <button
                onClick={handleSaveSettings}
                disabled={loading}
                className="bg-emerald-600 hover:bg-emerald-700 disabled:opacity-50 text-white px-6 py-3 rounded-lg font-medium transition-colors"
              >
                {loading ? 'Saving...' : 'Update Security Settings'}
              </button>
            </div>
          )}

          {/* Notifications Tab */}
          {activeTab === 'notifications' && (
            <div className="bg-slate-800 border border-slate-700 rounded-lg p-8 space-y-6">
              <h2 className="text-2xl font-bold text-slate-50">Notification Preferences</h2>

              <div className="space-y-4">
                {[
                  {
                    title: 'Trade Notifications',
                    description: 'Get notified when your trades are executed',
                  },
                  {
                    title: 'Deposit Alerts',
                    description: 'Receive alerts when deposits are confirmed',
                  },
                  {
                    title: 'Withdrawal Confirmation',
                    description: 'Get email confirmation for withdrawals',
                  },
                  {
                    title: 'Risk Alerts',
                    description: 'Notify when portfolio risk exceeds limits',
                  },
                  {
                    title: 'Marketing Emails',
                    description: 'Receive emails about new features and promotions',
                  },
                  {
                    title: 'Weekly Summary',
                    description: 'Get a weekly report of your trading activity',
                  },
                ].map((option, i) => (
                  <label
                    key={i}
                    className="flex items-center p-4 rounded-lg border border-slate-600 hover:border-emerald-400 cursor-pointer transition-colors"
                  >
                    <input
                      type="checkbox"
                      defaultChecked={i !== 4}
                      className="w-4 h-4 rounded"
                    />
                    <div className="ml-4">
                      <p className="font-medium text-slate-50">{option.title}</p>
                      <p className="text-sm text-slate-400">{option.description}</p>
                    </div>
                  </label>
                ))}
              </div>

              <button
                onClick={handleSaveSettings}
                disabled={loading}
                className="bg-emerald-600 hover:bg-emerald-700 disabled:opacity-50 text-white px-6 py-3 rounded-lg font-medium transition-colors"
              >
                {loading ? 'Saving...' : 'Save Notification Preferences'}
              </button>
            </div>
          )}

          {/* Preferences Tab */}
          {activeTab === 'preferences' && (
            <div className="bg-slate-800 border border-slate-700 rounded-lg p-8 space-y-6">
              <h2 className="text-2xl font-bold text-slate-50">Display Preferences</h2>

              {/* Theme */}
              <div>
                <label className="block text-sm font-medium text-slate-300 mb-2">
                  Theme
                </label>
                <select className="w-full bg-slate-900 border border-slate-600 rounded-lg px-4 py-3 text-slate-50 focus:outline-none focus:border-emerald-400">
                  <option>Dark (Default)</option>
                  <option>Light</option>
                </select>
              </div>

              {/* Currency */}
              <div>
                <label className="block text-sm font-medium text-slate-300 mb-2">
                  Default Currency
                </label>
                <select className="w-full bg-slate-900 border border-slate-600 rounded-lg px-4 py-3 text-slate-50 focus:outline-none focus:border-emerald-400">
                  <option>USD (US Dollar)</option>
                  <option>EUR (Euro)</option>
                  <option>GBP (British Pound)</option>
                  <option>JPY (Japanese Yen)</option>
                </select>
              </div>

              {/* Time Zone */}
              <div>
                <label className="block text-sm font-medium text-slate-300 mb-2">
                  Time Zone
                </label>
                <select className="w-full bg-slate-900 border border-slate-600 rounded-lg px-4 py-3 text-slate-50 focus:outline-none focus:border-emerald-400">
                  <option>UTC</option>
                  <option>America/New_York</option>
                  <option>Europe/London</option>
                  <option>Asia/Tokyo</option>
                </select>
              </div>

              {/* Date Format */}
              <div>
                <label className="block text-sm font-medium text-slate-300 mb-2">
                  Date Format
                </label>
                <select className="w-full bg-slate-900 border border-slate-600 rounded-lg px-4 py-3 text-slate-50 focus:outline-none focus:border-emerald-400">
                  <option>MM/DD/YYYY</option>
                  <option>DD/MM/YYYY</option>
                  <option>YYYY-MM-DD</option>
                </select>
              </div>

              <button
                onClick={handleSaveSettings}
                disabled={loading}
                className="bg-emerald-600 hover:bg-emerald-700 disabled:opacity-50 text-white px-6 py-3 rounded-lg font-medium transition-colors"
              >
                {loading ? 'Saving...' : 'Save Preferences'}
              </button>
            </div>
          )}
        </div>
      </main>
    </div>
  );
}
