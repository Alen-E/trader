'use client';

import { Toaster } from 'sonner';

/**
 * Global Toast Provider
 * Provides Sonner toast notifications throughout the app
 * Usage: import { toast } from 'sonner' and call: 
 *   - toast.success('message')
 *   - toast.error('message') 
 *   - toast.loading('message')
 *   - toast.promise(promise, {...})
 */
export function ToastProvider() {
  return (
    <Toaster
      theme="dark"
      position="top-right"
      toastOptions={{
        style: {
          background: '#1e293b',
          border: '1px solid #334155',
          color: '#f1f5f9',
        },
        classNames: {
          toast: 'bg-slate-800 border border-slate-700',
          title: 'text-slate-100 font-semibold',
          description: 'text-slate-300',
          success: 'bg-emerald-900 border-emerald-700',
          error: 'bg-red-900 border-red-700',
          warning: 'bg-yellow-900 border-yellow-700',
          info: 'bg-blue-900 border-blue-700',
        },
      }}
      duration={4000}
    />
  );
}
