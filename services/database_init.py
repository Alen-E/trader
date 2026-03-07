"""
PHASE 8: Production-Grade Database Initialization
Multi-tenant isolation, audit logging, indexes, and constraints
"""

import os
from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker

# Database configuration
DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "postgresql://postgres:root@localhost:5432/trading"
)

def init_database():
    """Initialize production-grade database schema."""
    
    engine = create_engine(DATABASE_URL, echo=False)
    
    # Create all tables from models
    from user_service.app.models import Base as UserBase
    from wallet_service.app.models import Base as WalletBase
    from execution_service.app.models import Base as ExecutionBase
    
    UserBase.metadata.create_all(engine)
    WalletBase.metadata.create_all(engine)
    ExecutionBase.metadata.create_all(engine)
    
    with engine.connect() as conn:
        # ===================================================================
        # PHASE 8.1: Multi-Tenant Isolation Indexes
        # ===================================================================
        
        print("Creating indexes for multi-tenant isolation...")
        
        # Core user isolation indexes
        indexes = [
            # User Service
            ("CREATE INDEX IF NOT EXISTS idx_wallets_user_id ON wallets(user_id)", "Wallet user isolation"),
            ("CREATE INDEX IF NOT EXISTS idx_transactions_user_id ON transactions(user_id)", "Transaction user isolation"),
            ("CREATE INDEX IF NOT EXISTS idx_deposits_user_id ON deposits(user_id)", "Deposit user isolation"),
            ("CREATE INDEX IF NOT EXISTS idx_withdrawals_user_id ON withdrawals(user_id)", "Withdrawal user isolation"),
            
            # Trading Service
            ("CREATE INDEX IF NOT EXISTS idx_trades_user_id ON trades(user_id)", "Trade user isolation"),
            ("CREATE INDEX IF NOT EXISTS idx_trades_status_user ON trades(status, user_id)", "Trade lookup by user"),
            ("CREATE INDEX IF NOT EXISTS idx_orders_user_id ON orders(user_id)", "Order user isolation"),
            
            # Strategy Service
            ("CREATE INDEX IF NOT EXISTS idx_strategies_user_id ON strategies(user_id)", "Strategy user isolation"),
            ("CREATE INDEX IF NOT EXISTS idx_strategy_runs_user_id ON strategy_runs(user_id)", "Strategy run user isolation"),
            
            # Risk Service
            ("CREATE INDEX IF NOT EXISTS idx_risk_params_user_id ON risk_parameters(user_id)", "Risk param user isolation"),
            ("CREATE INDEX IF NOT EXISTS idx_positions_user_id ON positions(user_id)", "Position user isolation"),
            
            # Audit Service
            ("CREATE INDEX IF NOT EXISTS idx_audit_logs_user_id ON audit_logs(user_id)", "Audit lookup by user"),
            ("CREATE INDEX IF NOT EXISTS idx_audit_logs_timestamp ON audit_logs(timestamp DESC)", "Recent audit logs"),
            ("CREATE INDEX IF NOT EXISTS idx_audit_logs_action ON audit_logs(action_type)", "Audit by action"),
            
            # Foreign Key Constraints
            ("ALTER TABLE audit_logs ADD CONSTRAINT fk_audit_user FOREIGN KEY (user_id) REFERENCES users(user_id) ON DELETE CASCADE", "Audit-User FK"),
            ("ALTER TABLE wallets ADD CONSTRAINT fk_wallet_user FOREIGN KEY (user_id) REFERENCES users(user_id) ON DELETE CASCADE", "Wallet-User FK"),
            ("ALTER TABLE trades ADD CONSTRAINT fk_trade_user FOREIGN KEY (user_id) REFERENCES users(user_id) ON DELETE CASCADE", "Trade-User FK"),
            ("ALTER TABLE strategies ADD CONSTRAINT fk_strategy_user FOREIGN KEY (user_id) REFERENCES users(user_id) ON DELETE CASCADE", "Strategy-User FK"),
            
            # Unique Constraints
            ("ALTER TABLE api_keys ADD CONSTRAINT uk_api_key UNIQUE (key_hash)", "API key uniqueness"),
            ("ALTER TABLE users ADD CONSTRAINT uk_email UNIQUE (email)", "Email uniqueness"),
        ]
        
        for sql, description in indexes:
            try:
                conn.execute(text(sql))
                print(f"  ✓ {description}")
            except Exception as e:
                if "already exists" not in str(e).lower():
                    print(f"  ⚠ {description}: {str(e)}")
        
        # ===================================================================
        # PHASE 8.6: Database Validation
        # ===================================================================
        
        print("\nValidating database constraints...")
        
        # Check for nullable critical fields
        validation_queries = [
            (
                "SELECT COUNT(*) FROM information_schema.columns WHERE table_name='users' AND column_name='user_id' AND is_nullable='YES'",
                "User ID should not be nullable"
            ),
            (
                "SELECT COUNT(*) FROM information_schema.columns WHERE table_name='wallets' AND column_name='user_id' AND is_nullable='YES'",
                "Wallet user_id should not be nullable"
            ),
        ]
        
        for sql, validation in validation_queries:
            try:
                result = conn.execute(text(sql)).scalar()
                if result == 0:
                    print(f"  ✓ {validation}")
                else:
                    print(f"  ⚠ {validation}: Found {result} nullable critical fields")
            except Exception as e:
                print(f"  ⚠ {validation}: {str(e)}")
        
        conn.commit()
    
    print("\n✓ Database initialization complete!")


if __name__ == "__main__":
    init_database()
