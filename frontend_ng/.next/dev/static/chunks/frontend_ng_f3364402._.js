(globalThis.TURBOPACK || (globalThis.TURBOPACK = [])).push([typeof document === "object" ? document.currentScript : undefined,
"[project]/frontend_ng/providers/ToastProvider.tsx [app-client] (ecmascript)", ((__turbopack_context__) => {
"use strict";

__turbopack_context__.s([
    "ToastProvider",
    ()=>ToastProvider
]);
var __TURBOPACK__imported__module__$5b$project$5d2f$frontend_ng$2f$node_modules$2f$next$2f$dist$2f$compiled$2f$react$2f$jsx$2d$dev$2d$runtime$2e$js__$5b$app$2d$client$5d$__$28$ecmascript$29$__ = __turbopack_context__.i("[project]/frontend_ng/node_modules/next/dist/compiled/react/jsx-dev-runtime.js [app-client] (ecmascript)");
var __TURBOPACK__imported__module__$5b$project$5d2f$frontend_ng$2f$node_modules$2f$sonner$2f$dist$2f$index$2e$mjs__$5b$app$2d$client$5d$__$28$ecmascript$29$__ = __turbopack_context__.i("[project]/frontend_ng/node_modules/sonner/dist/index.mjs [app-client] (ecmascript)");
'use client';
;
;
function ToastProvider() {
    return /*#__PURE__*/ (0, __TURBOPACK__imported__module__$5b$project$5d2f$frontend_ng$2f$node_modules$2f$next$2f$dist$2f$compiled$2f$react$2f$jsx$2d$dev$2d$runtime$2e$js__$5b$app$2d$client$5d$__$28$ecmascript$29$__["jsxDEV"])(__TURBOPACK__imported__module__$5b$project$5d2f$frontend_ng$2f$node_modules$2f$sonner$2f$dist$2f$index$2e$mjs__$5b$app$2d$client$5d$__$28$ecmascript$29$__["Toaster"], {
        theme: "dark",
        position: "top-right",
        toastOptions: {
            style: {
                background: '#1e293b',
                border: '1px solid #334155',
                color: '#f1f5f9'
            },
            classNames: {
                toast: 'bg-slate-800 border border-slate-700',
                title: 'text-slate-100 font-semibold',
                description: 'text-slate-300',
                success: 'bg-emerald-900 border-emerald-700',
                error: 'bg-red-900 border-red-700',
                warning: 'bg-yellow-900 border-yellow-700',
                info: 'bg-blue-900 border-blue-700'
            }
        },
        duration: 4000
    }, void 0, false, {
        fileName: "[project]/frontend_ng/providers/ToastProvider.tsx",
        lineNumber: 16,
        columnNumber: 5
    }, this);
}
_c = ToastProvider;
var _c;
__turbopack_context__.k.register(_c, "ToastProvider");
if (typeof globalThis.$RefreshHelpers$ === 'object' && globalThis.$RefreshHelpers !== null) {
    __turbopack_context__.k.registerExports(__turbopack_context__.m, globalThis.$RefreshHelpers$);
}
}),
"[project]/frontend_ng/lib/api.ts [app-client] (ecmascript)", ((__turbopack_context__) => {
"use strict";

__turbopack_context__.s([
    "apiClient",
    ()=>apiClient,
    "apiService",
    ()=>apiService,
    "handleApiError",
    ()=>handleApiError
]);
var __TURBOPACK__imported__module__$5b$project$5d2f$frontend_ng$2f$node_modules$2f$next$2f$dist$2f$build$2f$polyfills$2f$process$2e$js__$5b$app$2d$client$5d$__$28$ecmascript$29$__ = /*#__PURE__*/ __turbopack_context__.i("[project]/frontend_ng/node_modules/next/dist/build/polyfills/process.js [app-client] (ecmascript)");
var __TURBOPACK__imported__module__$5b$project$5d2f$frontend_ng$2f$node_modules$2f$axios$2f$lib$2f$axios$2e$js__$5b$app$2d$client$5d$__$28$ecmascript$29$__ = __turbopack_context__.i("[project]/frontend_ng/node_modules/axios/lib/axios.js [app-client] (ecmascript)");
;
// Track backend availability
let backendAvailable = true;
const checkBackendAvailability = async ()=>{
    try {
        await __TURBOPACK__imported__module__$5b$project$5d2f$frontend_ng$2f$node_modules$2f$axios$2f$lib$2f$axios$2e$js__$5b$app$2d$client$5d$__$28$ecmascript$29$__["default"].get(`${("TURBOPACK compile-time value", "http://localhost:9000") || 'http://localhost:9000'}/health`, {
            timeout: 2000
        });
        backendAvailable = true;
    } catch  {
        backendAvailable = false;
    }
};
// Check backend on app load
if ("TURBOPACK compile-time truthy", 1) {
    checkBackendAvailability();
}
const apiClient = __TURBOPACK__imported__module__$5b$project$5d2f$frontend_ng$2f$node_modules$2f$axios$2f$lib$2f$axios$2e$js__$5b$app$2d$client$5d$__$28$ecmascript$29$__["default"].create({
    baseURL: ("TURBOPACK compile-time value", "http://localhost:9000") || 'http://localhost:9000',
    timeout: 30000,
    withCredentials: true,
    headers: {
        'Content-Type': 'application/json'
    }
});
// Request interceptor - Add JWT token
apiClient.interceptors.request.use((config)=>{
    // Get token from localStorage or cookies
    const token = ("TURBOPACK compile-time truthy", 1) ? localStorage.getItem('auth_token') : "TURBOPACK unreachable";
    if (token) {
        config.headers.Authorization = `Bearer ${token}`;
    }
    return config;
}, (error)=>{
    return Promise.reject(error);
});
// Response interceptor - Handle errors and token refresh
apiClient.interceptors.response.use((response)=>response, async (error)=>{
    const originalRequest = error.config;
    // Handle 401 - Token expired or invalid
    if (error.response?.status === 401 && !originalRequest._retry) {
        originalRequest._retry = true;
        try {
            // Get refresh token from localStorage
            const refreshToken = ("TURBOPACK compile-time truthy", 1) ? localStorage.getItem('refresh_token') : "TURBOPACK unreachable";
            if (!refreshToken) {
                throw new Error('No refresh token available');
            }
            // Try to refresh token
            const response = await __TURBOPACK__imported__module__$5b$project$5d2f$frontend_ng$2f$node_modules$2f$axios$2f$lib$2f$axios$2e$js__$5b$app$2d$client$5d$__$28$ecmascript$29$__["default"].post(`${("TURBOPACK compile-time value", "http://localhost:9000") || 'http://localhost:9000'}/api/auth/refresh`, {
                refresh_token: refreshToken
            }, {
                withCredentials: true
            });
            const { access_token, refresh_token: newRefreshToken } = response.data;
            localStorage.setItem('auth_token', access_token);
            if (newRefreshToken) {
                localStorage.setItem('refresh_token', newRefreshToken);
            }
            // Retry original request
            if (originalRequest.headers) {
                originalRequest.headers.Authorization = `Bearer ${access_token}`;
            }
            return apiClient(originalRequest);
        } catch (refreshError) {
            // Refresh failed - clear auth and redirect to login
            if ("TURBOPACK compile-time truthy", 1) {
                localStorage.removeItem('auth_token');
                localStorage.removeItem('refresh_token');
                localStorage.removeItem('user');
                window.location.href = '/login?reason=session_expired';
            }
            return Promise.reject(refreshError);
        }
    }
    // Handle 429 - Rate limited
    if (error.response?.status === 429) {
        const retryAfter = error.response.headers['retry-after'] || 60;
        const waitSeconds = typeof retryAfter === 'string' ? parseInt(retryAfter) : retryAfter;
        // Wait and retry
        await new Promise((resolve)=>setTimeout(resolve, waitSeconds * 1000));
        return apiClient(originalRequest);
    }
    return Promise.reject(error);
});
const apiService = {
    // Auth endpoints
    login: async (email, password)=>{
        return await apiClient.post('/api/auth/login', {
            email,
            password
        });
    },
    register: async (email, password, username)=>{
        return await apiClient.post('/api/auth/register', {
            email,
            password,
            username
        });
    },
    refreshToken: async (refreshToken)=>{
        return await apiClient.post('/api/auth/refresh', {
            refresh_token: refreshToken
        });
    },
    getProfile: async ()=>{
        return await apiClient.get('/api/auth/me');
    },
    logout: ()=>apiClient.post('/api/user/logout'),
    // Wallet endpoints
    getWallet: ()=>apiClient.get('/api/wallet/balance'),
    deposit: (amount, currency)=>apiClient.post('/api/wallet/deposit', {
            amount,
            currency
        }),
    withdraw: (amount, currency, destination)=>apiClient.post('/api/wallet/withdraw', {
            amount,
            currency,
            destination
        }),
    getTransactionHistory: (limit = 50, offset = 0)=>apiClient.get(`/api/wallet/transactions?limit=${limit}&offset=${offset}`),
    // Trading endpoints
    getTrades: (status)=>apiClient.get(`/api/execution/trades${status ? `?status=${status}` : ''}`),
    executeTrade: (data)=>apiClient.post('/api/execution/execute', data),
    cancelTrade: (tradeId)=>apiClient.post(`/api/execution/cancel/${tradeId}`, {}),
    // Subscription endpoints
    getSubscriptionPlans: ()=>apiClient.get('/api/subscription/plans'),
    getCurrentSubscription: ()=>apiClient.get('/api/subscription/current'),
    upgradeSubscription: (tier)=>apiClient.post('/api/subscription/upgrade', {
            tier
        }),
    // Risk endpoints
    getRiskMetrics: ()=>apiClient.get('/api/risk/metrics'),
    getRiskLimits: ()=>apiClient.get('/api/risk/limits'),
    // System endpoints
    getSystemStatus: ()=>apiClient.get('/api/gateway/health/services'),
    getServiceStatus: ()=>apiClient.get('/api/gateway/health'),
    // ML/Strategy endpoints
    generateSignal: (symbol, features)=>apiClient.post('/api/strategy/signal/generate', {
            symbol,
            features
        }),
    getSignalHistory: (symbol, limit)=>apiClient.get(`/api/strategy/signals${symbol ? `?symbol=${symbol}&limit=${limit || 50}` : '?limit=' + (limit || 50)}`),
    getMarketSignals: ()=>apiClient.get('/api/strategy/market-signals')
};
const handleApiError = (error)=>{
    if (__TURBOPACK__imported__module__$5b$project$5d2f$frontend_ng$2f$node_modules$2f$axios$2f$lib$2f$axios$2e$js__$5b$app$2d$client$5d$__$28$ecmascript$29$__["default"].isAxiosError(error)) {
        return {
            code: error.response?.status?.toString() || 'NETWORK_ERROR',
            message: error.response?.data?.message || error.message || 'An error occurred',
            details: error.response?.data
        };
    }
    return {
        code: 'UNKNOWN_ERROR',
        message: 'An unexpected error occurred'
    };
};
if (typeof globalThis.$RefreshHelpers$ === 'object' && globalThis.$RefreshHelpers !== null) {
    __turbopack_context__.k.registerExports(__turbopack_context__.m, globalThis.$RefreshHelpers$);
}
}),
"[project]/frontend_ng/lib/store.ts [app-client] (ecmascript)", ((__turbopack_context__) => {
"use strict";

__turbopack_context__.s([
    "useAuthStore",
    ()=>useAuthStore,
    "useRiskStore",
    ()=>useRiskStore,
    "useStore",
    ()=>useStore,
    "useSubscriptionStore",
    ()=>useSubscriptionStore,
    "useTradingStore",
    ()=>useTradingStore,
    "useWalletStore",
    ()=>useWalletStore
]);
var __TURBOPACK__imported__module__$5b$project$5d2f$frontend_ng$2f$node_modules$2f$zustand$2f$esm$2f$index$2e$mjs__$5b$app$2d$client$5d$__$28$ecmascript$29$__$3c$locals$3e$__ = __turbopack_context__.i("[project]/frontend_ng/node_modules/zustand/esm/index.mjs [app-client] (ecmascript) <locals>");
var __TURBOPACK__imported__module__$5b$project$5d2f$frontend_ng$2f$node_modules$2f$zustand$2f$esm$2f$middleware$2e$mjs__$5b$app$2d$client$5d$__$28$ecmascript$29$__ = __turbopack_context__.i("[project]/frontend_ng/node_modules/zustand/esm/middleware.mjs [app-client] (ecmascript)");
var __TURBOPACK__imported__module__$5b$project$5d2f$frontend_ng$2f$lib$2f$api$2e$ts__$5b$app$2d$client$5d$__$28$ecmascript$29$__ = __turbopack_context__.i("[project]/frontend_ng/lib/api.ts [app-client] (ecmascript)");
;
;
;
const useAuthStore = (0, __TURBOPACK__imported__module__$5b$project$5d2f$frontend_ng$2f$node_modules$2f$zustand$2f$esm$2f$index$2e$mjs__$5b$app$2d$client$5d$__$28$ecmascript$29$__$3c$locals$3e$__["create"])()((0, __TURBOPACK__imported__module__$5b$project$5d2f$frontend_ng$2f$node_modules$2f$zustand$2f$esm$2f$middleware$2e$mjs__$5b$app$2d$client$5d$__$28$ecmascript$29$__["devtools"])((0, __TURBOPACK__imported__module__$5b$project$5d2f$frontend_ng$2f$node_modules$2f$zustand$2f$esm$2f$middleware$2e$mjs__$5b$app$2d$client$5d$__$28$ecmascript$29$__["persist"])((set)=>({
        user: null,
        token: null,
        isAuthenticated: false,
        isLoading: false,
        error: null,
        login: async (email, password)=>{
            set({
                isLoading: true,
                error: null
            });
            try {
                const response = await __TURBOPACK__imported__module__$5b$project$5d2f$frontend_ng$2f$lib$2f$api$2e$ts__$5b$app$2d$client$5d$__$28$ecmascript$29$__["apiService"].login(email, password);
                const data = response.data?.data || response.data;
                if (!data || !data.access_token) {
                    set({
                        error: 'Invalid response from server',
                        isLoading: false
                    });
                    return;
                }
                const { access_token, refresh_token, user } = data;
                localStorage.setItem('auth_token', access_token);
                if (refresh_token) {
                    localStorage.setItem('refresh_token', refresh_token);
                }
                set({
                    token: access_token,
                    user,
                    isAuthenticated: true,
                    isLoading: false
                });
            } catch (error) {
                set({
                    error: error.response?.data?.message || 'Login failed',
                    isLoading: false
                });
                throw error;
            }
        },
        register: async (email, password, username)=>{
            set({
                isLoading: true,
                error: null
            });
            try {
                const response = await __TURBOPACK__imported__module__$5b$project$5d2f$frontend_ng$2f$lib$2f$api$2e$ts__$5b$app$2d$client$5d$__$28$ecmascript$29$__["apiService"].register(email, password, username);
                const data = response.data?.data || response.data;
                if (!data || !data.access_token) {
                    set({
                        error: 'Invalid response from server',
                        isLoading: false
                    });
                    return;
                }
                const { access_token, refresh_token, user } = data;
                localStorage.setItem('auth_token', access_token);
                if (refresh_token) {
                    localStorage.setItem('refresh_token', refresh_token);
                }
                set({
                    token: access_token,
                    user,
                    isAuthenticated: true,
                    isLoading: false
                });
            } catch (error) {
                set({
                    error: error.response?.data?.message || 'Registration failed',
                    isLoading: false
                });
                throw error;
            }
        },
        logout: ()=>{
            localStorage.removeItem('auth_token');
            localStorage.removeItem('refresh_token');
            set({
                user: null,
                token: null,
                isAuthenticated: false,
                error: null
            });
        },
        setUser: (user)=>set({
                user
            }),
        setError: (error)=>set({
                error
            }),
        clearAuth: ()=>{
            localStorage.removeItem('auth_token');
            set({
                user: null,
                token: null,
                isAuthenticated: false
            });
        }
    }), {
    name: 'auth-store',
    partialize: (state)=>({
            token: state.token,
            user: state.user,
            isAuthenticated: state.isAuthenticated
        })
})));
const useWalletStore = (0, __TURBOPACK__imported__module__$5b$project$5d2f$frontend_ng$2f$node_modules$2f$zustand$2f$esm$2f$index$2e$mjs__$5b$app$2d$client$5d$__$28$ecmascript$29$__$3c$locals$3e$__["create"])()((set)=>({
        wallet: null,
        transactions: [],
        isLoading: false,
        error: null,
        fetchWallet: async ()=>{
            set({
                isLoading: true,
                error: null
            });
            try {
                const response = await __TURBOPACK__imported__module__$5b$project$5d2f$frontend_ng$2f$lib$2f$api$2e$ts__$5b$app$2d$client$5d$__$28$ecmascript$29$__["apiService"].getWallet();
                const data = response.data?.data;
                if (!data?.wallet) throw new Error('Invalid wallet response');
                set({
                    wallet: data.wallet,
                    isLoading: false
                });
            } catch (error) {
                set({
                    error: error.response?.data?.message || 'Failed to fetch wallet',
                    isLoading: false
                });
            }
        },
        deposit: async (amount, currency)=>{
            set({
                isLoading: true,
                error: null
            });
            try {
                await __TURBOPACK__imported__module__$5b$project$5d2f$frontend_ng$2f$lib$2f$api$2e$ts__$5b$app$2d$client$5d$__$28$ecmascript$29$__["apiService"].deposit(amount, currency);
                // Refresh wallet
                const walletState = useWalletStore.getState();
                await walletState.fetchWallet();
                set({
                    isLoading: false
                });
            } catch (error) {
                set({
                    error: error.response?.data?.message || 'Deposit failed',
                    isLoading: false
                });
                throw error;
            }
        },
        withdraw: async (amount, currency, destination)=>{
            set({
                isLoading: true,
                error: null
            });
            try {
                await __TURBOPACK__imported__module__$5b$project$5d2f$frontend_ng$2f$lib$2f$api$2e$ts__$5b$app$2d$client$5d$__$28$ecmascript$29$__["apiService"].withdraw(amount, currency, destination);
                const walletState = useWalletStore.getState();
                await walletState.fetchWallet();
                set({
                    isLoading: false
                });
            } catch (error) {
                set({
                    error: error.response?.data?.message || 'Withdrawal failed',
                    isLoading: false
                });
                throw error;
            }
        },
        fetchTransactions: async (limit = 50)=>{
            try {
                const response = await __TURBOPACK__imported__module__$5b$project$5d2f$frontend_ng$2f$lib$2f$api$2e$ts__$5b$app$2d$client$5d$__$28$ecmascript$29$__["apiService"].getTransactionHistory(limit);
                const data = response.data?.data;
                if (!data?.transactions) throw new Error('Invalid transactions response');
                set({
                    transactions: data.transactions
                });
            } catch (error) {
                set({
                    error: error.response?.data?.message || 'Failed to fetch transactions'
                });
            }
        }
    }));
const useTradingStore = (0, __TURBOPACK__imported__module__$5b$project$5d2f$frontend_ng$2f$node_modules$2f$zustand$2f$esm$2f$index$2e$mjs__$5b$app$2d$client$5d$__$28$ecmascript$29$__$3c$locals$3e$__["create"])()((set)=>({
        trades: [],
        selectedTrade: null,
        isExecuting: false,
        tradesUsedToday: 0,
        maxTradesPerDay: 3,
        error: null,
        fetchTrades: async ()=>{
            try {
                const response = await __TURBOPACK__imported__module__$5b$project$5d2f$frontend_ng$2f$lib$2f$api$2e$ts__$5b$app$2d$client$5d$__$28$ecmascript$29$__["apiService"].getTrades();
                const data = response.data?.data;
                if (!data?.trades) throw new Error('Invalid trades response');
                set({
                    trades: data.trades
                });
            } catch (error) {
                set({
                    error: error.response?.data?.message || 'Failed to fetch trades'
                });
            }
        },
        executeTrade: async (data)=>{
            set({
                isExecuting: true,
                error: null
            });
            try {
                const response = await __TURBOPACK__imported__module__$5b$project$5d2f$frontend_ng$2f$lib$2f$api$2e$ts__$5b$app$2d$client$5d$__$28$ecmascript$29$__["apiService"].executeTrade(data);
                const respData = response.data?.data;
                if (!respData?.trade_id) throw new Error('Invalid trade response');
                const tradeId = respData.trade_id;
                // Refresh trades
                const tradingState = useTradingStore.getState();
                await tradingState.fetchTrades();
                set({
                    isExecuting: false
                });
                return tradeId;
            } catch (error) {
                const errorMessage = error.response?.data?.message || 'Trade execution failed';
                set({
                    error: errorMessage,
                    isExecuting: false
                });
                throw error;
            }
        },
        cancelTrade: async (tradeId)=>{
            try {
                await __TURBOPACK__imported__module__$5b$project$5d2f$frontend_ng$2f$lib$2f$api$2e$ts__$5b$app$2d$client$5d$__$28$ecmascript$29$__["apiService"].cancelTrade(tradeId);
                const tradingState = useTradingStore.getState();
                await tradingState.fetchTrades();
            } catch (error) {
                set({
                    error: error.response?.data?.message || 'Failed to cancel trade'
                });
                throw error;
            }
        },
        selectTrade: (trade)=>set({
                selectedTrade: trade
            }),
        setTradeLimit: (used, max)=>{
            set({
                tradesUsedToday: used,
                maxTradesPerDay: max
            });
        }
    }));
const useSubscriptionStore = (0, __TURBOPACK__imported__module__$5b$project$5d2f$frontend_ng$2f$node_modules$2f$zustand$2f$esm$2f$index$2e$mjs__$5b$app$2d$client$5d$__$28$ecmascript$29$__$3c$locals$3e$__["create"])()((set)=>({
        subscription: null,
        plans: [],
        isLoading: false,
        fetchSubscription: async ()=>{
            set({
                isLoading: true
            });
            try {
                const response = await __TURBOPACK__imported__module__$5b$project$5d2f$frontend_ng$2f$lib$2f$api$2e$ts__$5b$app$2d$client$5d$__$28$ecmascript$29$__["apiService"].getCurrentSubscription();
                const data = response.data?.data;
                if (!data?.subscription) throw new Error('Invalid subscription response');
                set({
                    subscription: data.subscription,
                    isLoading: false
                });
            } catch (error) {
                set({
                    isLoading: false
                });
            }
        },
        fetchPlans: async ()=>{
            try {
                const response = await __TURBOPACK__imported__module__$5b$project$5d2f$frontend_ng$2f$lib$2f$api$2e$ts__$5b$app$2d$client$5d$__$28$ecmascript$29$__["apiService"].getSubscriptionPlans();
                const data = response.data?.data;
                if (!data?.plans) throw new Error('Invalid plans response');
                set({
                    plans: data.plans
                });
            } catch (error) {
                console.error('Failed to fetch plans');
            }
        },
        upgrade: async (tier)=>{
            try {
                await __TURBOPACK__imported__module__$5b$project$5d2f$frontend_ng$2f$lib$2f$api$2e$ts__$5b$app$2d$client$5d$__$28$ecmascript$29$__["apiService"].upgradeSubscription(tier);
                const subState = useSubscriptionStore.getState();
                await subState.fetchSubscription();
            } catch (error) {
                throw error;
            }
        }
    }));
const useRiskStore = (0, __TURBOPACK__imported__module__$5b$project$5d2f$frontend_ng$2f$node_modules$2f$zustand$2f$esm$2f$index$2e$mjs__$5b$app$2d$client$5d$__$28$ecmascript$29$__$3c$locals$3e$__["create"])()((set)=>({
        metrics: null,
        limits: [],
        isLoading: false,
        fetchMetrics: async ()=>{
            set({
                isLoading: true
            });
            try {
                const response = await __TURBOPACK__imported__module__$5b$project$5d2f$frontend_ng$2f$lib$2f$api$2e$ts__$5b$app$2d$client$5d$__$28$ecmascript$29$__["apiService"].getRiskMetrics();
                const data = response.data?.data;
                if (!data?.risk_metrics) throw new Error('Invalid metrics response');
                set({
                    metrics: data.risk_metrics,
                    isLoading: false
                });
            } catch (error) {
                set({
                    isLoading: false
                });
            }
        },
        fetchLimits: async ()=>{
            try {
                const response = await __TURBOPACK__imported__module__$5b$project$5d2f$frontend_ng$2f$lib$2f$api$2e$ts__$5b$app$2d$client$5d$__$28$ecmascript$29$__["apiService"].getRiskLimits();
                const data = response.data?.data;
                if (!data?.limits) throw new Error('Invalid limits response');
                set({
                    limits: data.limits
                });
            } catch (error) {
                console.error('Failed to fetch risk limits');
            }
        }
    }));
const useStore = useAuthStore;
if (typeof globalThis.$RefreshHelpers$ === 'object' && globalThis.$RefreshHelpers !== null) {
    __turbopack_context__.k.registerExports(__turbopack_context__.m, globalThis.$RefreshHelpers$);
}
}),
"[project]/frontend_ng/lib/auth-context.tsx [app-client] (ecmascript)", ((__turbopack_context__) => {
"use strict";

__turbopack_context__.s([
    "AuthProvider",
    ()=>AuthProvider,
    "useAuth",
    ()=>useAuth,
    "useIsAdmin",
    ()=>useIsAdmin,
    "useIsAuthenticated",
    ()=>useIsAuthenticated,
    "useIsTrader",
    ()=>useIsTrader
]);
var __TURBOPACK__imported__module__$5b$project$5d2f$frontend_ng$2f$node_modules$2f$next$2f$dist$2f$compiled$2f$react$2f$jsx$2d$dev$2d$runtime$2e$js__$5b$app$2d$client$5d$__$28$ecmascript$29$__ = __turbopack_context__.i("[project]/frontend_ng/node_modules/next/dist/compiled/react/jsx-dev-runtime.js [app-client] (ecmascript)");
var __TURBOPACK__imported__module__$5b$project$5d2f$frontend_ng$2f$node_modules$2f$next$2f$dist$2f$compiled$2f$react$2f$index$2e$js__$5b$app$2d$client$5d$__$28$ecmascript$29$__ = __turbopack_context__.i("[project]/frontend_ng/node_modules/next/dist/compiled/react/index.js [app-client] (ecmascript)");
var __TURBOPACK__imported__module__$5b$project$5d2f$frontend_ng$2f$node_modules$2f$next$2f$navigation$2e$js__$5b$app$2d$client$5d$__$28$ecmascript$29$__ = __turbopack_context__.i("[project]/frontend_ng/node_modules/next/navigation.js [app-client] (ecmascript)");
var __TURBOPACK__imported__module__$5b$project$5d2f$frontend_ng$2f$lib$2f$store$2e$ts__$5b$app$2d$client$5d$__$28$ecmascript$29$__ = __turbopack_context__.i("[project]/frontend_ng/lib/store.ts [app-client] (ecmascript)");
;
var _s = __turbopack_context__.k.signature(), _s1 = __turbopack_context__.k.signature(), _s2 = __turbopack_context__.k.signature(), _s3 = __turbopack_context__.k.signature(), _s4 = __turbopack_context__.k.signature();
/**
 * Authentication Context
 * Manages global authentication state, role-based access, and protected routes
 * Provides useAuth hook for accessing auth state in any component
 */ 'use client';
;
;
;
// Create context with undefined default
const AuthContext = /*#__PURE__*/ (0, __TURBOPACK__imported__module__$5b$project$5d2f$frontend_ng$2f$node_modules$2f$next$2f$dist$2f$compiled$2f$react$2f$index$2e$js__$5b$app$2d$client$5d$__$28$ecmascript$29$__["createContext"])(undefined);
function AuthProvider({ children }) {
    _s();
    const router = (0, __TURBOPACK__imported__module__$5b$project$5d2f$frontend_ng$2f$node_modules$2f$next$2f$navigation$2e$js__$5b$app$2d$client$5d$__$28$ecmascript$29$__["useRouter"])();
    const { user, token, isAuthenticated, setUser, logout: storeLogout } = (0, __TURBOPACK__imported__module__$5b$project$5d2f$frontend_ng$2f$lib$2f$store$2e$ts__$5b$app$2d$client$5d$__$28$ecmascript$29$__["useAuthStore"])();
    const [isLoading, setIsLoading] = (0, __TURBOPACK__imported__module__$5b$project$5d2f$frontend_ng$2f$node_modules$2f$next$2f$dist$2f$compiled$2f$react$2f$index$2e$js__$5b$app$2d$client$5d$__$28$ecmascript$29$__["useState"])(true);
    const [localUser, setLocalUser] = (0, __TURBOPACK__imported__module__$5b$project$5d2f$frontend_ng$2f$node_modules$2f$next$2f$dist$2f$compiled$2f$react$2f$index$2e$js__$5b$app$2d$client$5d$__$28$ecmascript$29$__["useState"])(null);
    // Initialize auth state from localStorage on mount
    (0, __TURBOPACK__imported__module__$5b$project$5d2f$frontend_ng$2f$node_modules$2f$next$2f$dist$2f$compiled$2f$react$2f$index$2e$js__$5b$app$2d$client$5d$__$28$ecmascript$29$__["useEffect"])({
        "AuthProvider.useEffect": ()=>{
            const initAuth = {
                "AuthProvider.useEffect.initAuth": async ()=>{
                    const storedToken = ("TURBOPACK compile-time truthy", 1) ? localStorage.getItem('auth_token') : "TURBOPACK unreachable";
                    const storedUser = ("TURBOPACK compile-time truthy", 1) ? localStorage.getItem('user') : "TURBOPACK unreachable";
                    if (storedToken && storedUser) {
                        try {
                            const parsedUser = JSON.parse(storedUser);
                            setLocalUser(parsedUser);
                        } catch (error) {
                            console.error('Failed to parse stored user:', error);
                            localStorage.removeItem('auth_token');
                            localStorage.removeItem('user');
                        }
                    }
                    setIsLoading(false);
                }
            }["AuthProvider.useEffect.initAuth"];
            initAuth();
        }
    }["AuthProvider.useEffect"], []);
    // Update local user when store user changes
    (0, __TURBOPACK__imported__module__$5b$project$5d2f$frontend_ng$2f$node_modules$2f$next$2f$dist$2f$compiled$2f$react$2f$index$2e$js__$5b$app$2d$client$5d$__$28$ecmascript$29$__["useEffect"])({
        "AuthProvider.useEffect": ()=>{
            if (user) {
                setLocalUser(user);
                if ("TURBOPACK compile-time truthy", 1) {
                    localStorage.setItem('user', JSON.stringify(user));
                }
            }
        }
    }["AuthProvider.useEffect"], [
        user
    ]);
    const handleLogout = ()=>{
        storeLogout();
        setLocalUser(null);
        router.push('/login');
    };
    const refreshUser = async ()=>{
        // This would call the backend to get fresh user data
        // For now, we just use what we have
        return Promise.resolve();
    };
    const value = {
        user: localUser,
        isAuthenticated: !!token && isAuthenticated,
        isLoading,
        userRole: localUser?.is_admin ? 'ADMIN' : 'TRADER',
        isAdmin: localUser?.is_admin || false,
        isTrader: !localUser?.is_admin,
        logout: handleLogout,
        refreshUser
    };
    return /*#__PURE__*/ (0, __TURBOPACK__imported__module__$5b$project$5d2f$frontend_ng$2f$node_modules$2f$next$2f$dist$2f$compiled$2f$react$2f$jsx$2d$dev$2d$runtime$2e$js__$5b$app$2d$client$5d$__$28$ecmascript$29$__["jsxDEV"])(AuthContext.Provider, {
        value: value,
        children: children
    }, void 0, false, {
        fileName: "[project]/frontend_ng/lib/auth-context.tsx",
        lineNumber: 90,
        columnNumber: 10
    }, this);
}
_s(AuthProvider, "oEUaXQGveUxrtxFzEnw9FyVfF88=", false, function() {
    return [
        __TURBOPACK__imported__module__$5b$project$5d2f$frontend_ng$2f$node_modules$2f$next$2f$navigation$2e$js__$5b$app$2d$client$5d$__$28$ecmascript$29$__["useRouter"],
        __TURBOPACK__imported__module__$5b$project$5d2f$frontend_ng$2f$lib$2f$store$2e$ts__$5b$app$2d$client$5d$__$28$ecmascript$29$__["useAuthStore"]
    ];
});
_c = AuthProvider;
function useAuth() {
    _s1();
    const context = (0, __TURBOPACK__imported__module__$5b$project$5d2f$frontend_ng$2f$node_modules$2f$next$2f$dist$2f$compiled$2f$react$2f$index$2e$js__$5b$app$2d$client$5d$__$28$ecmascript$29$__["useContext"])(AuthContext);
    if (!context) {
        throw new Error('useAuth must be used within AuthProvider');
    }
    return context;
}
_s1(useAuth, "b9L3QQ+jgeyIrH0NfHrJ8nn7VMU=");
function useIsAuthenticated() {
    _s2();
    const { isAuthenticated } = useAuth();
    return isAuthenticated;
}
_s2(useIsAuthenticated, "1LGxUrjNz4q7iKM/2JDC9lJQ3xY=", false, function() {
    return [
        useAuth
    ];
});
function useIsAdmin() {
    _s3();
    const { isAdmin } = useAuth();
    return isAdmin;
}
_s3(useIsAdmin, "uZqKbu+oyXjhAMUsS3Wb+3L9Gkw=", false, function() {
    return [
        useAuth
    ];
});
function useIsTrader() {
    _s4();
    const { isTrader } = useAuth();
    return isTrader;
}
_s4(useIsTrader, "AtY+8wHAa/2JfvcUbvgzTujeq/4=", false, function() {
    return [
        useAuth
    ];
});
var _c;
__turbopack_context__.k.register(_c, "AuthProvider");
if (typeof globalThis.$RefreshHelpers$ === 'object' && globalThis.$RefreshHelpers !== null) {
    __turbopack_context__.k.registerExports(__turbopack_context__.m, globalThis.$RefreshHelpers$);
}
}),
]);

//# sourceMappingURL=frontend_ng_f3364402._.js.map