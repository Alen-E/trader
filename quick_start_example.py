#!/usr/bin/env python3
"""
PLATFORM QUICK START - Generate a sample trading dataset
Demonstrates how to use the DatasetBuilder to create ML training data
"""

def main():
    """Quick start example: Build a complete training dataset."""
    
    from datetime import datetime, timedelta
    from services.ai_dataset.dataset_builder import DatasetBuilder
    import pandas as pd
    import numpy as np
    
    print("\n" + "="*80)
    print("AI TRADING PLATFORM - DATASET BUILDER QUICK START")
    print("="*80 + "\n")
    
    # Step 1: Create builder
    print("[STEP 1] Initialize DatasetBuilder")
    print("-" * 80)
    builder = DatasetBuilder(
        join_method='nearest',
        tolerance_seconds=3600
    )
    print("OK Builder created\n")
    
    # Step 2: Create sample market data
    print("[STEP 2] Generate sample market data")
    print("-" * 80)
    
    base_date = datetime(2024, 1, 1, 9, 30, 0)
    n_bars = 100
    
    market_data = {
        'timestamp': [base_date + timedelta(minutes=i) for i in range(n_bars)],
        'symbol': ['AAPL'] * n_bars,
        'open': np.random.uniform(150, 160, n_bars),
        'high': np.random.uniform(160, 170, n_bars),
        'low': np.random.uniform(140, 150, n_bars),
        'close': np.random.uniform(150, 160, n_bars),
        'volume': np.random.randint(1000000, 5000000, n_bars),
    }
    market_df = pd.DataFrame(market_data)
    
    builder.add_market_bars(market_df, 'AAPL')
    print(f"OK Added {n_bars} market bars\n")
    
    # Step 3: Add technical indicators
    print("[STEP 3] Generate technical indicators")
    print("-" * 80)
    
    indicators_data = {
        'timestamp': market_data['timestamp'],
        'symbol': ['AAPL'] * n_bars,
        'sma_20': np.random.uniform(150, 160, n_bars),
        'rsi_14': np.random.uniform(30, 70, n_bars),
    }
    indicators_df = pd.DataFrame(indicators_data)
    
    builder.add_indicators(indicators_df, 'AAPL')
    print(f"OK Added {n_bars} indicators\n")
    
    # Step 4: Add strategy signals
    print("[STEP 4] Generate strategy signals")
    print("-" * 80)
    
    signals_data = {
        'timestamp': market_data['timestamp'],
        'symbol': ['AAPL'] * n_bars,
        'signal': np.random.choice([1, 0, -1], n_bars),
        'confidence': np.random.uniform(0.5, 0.95, n_bars),
    }
    signals_df = pd.DataFrame(signals_data)
    
    builder.add_strategy_signals(signals_df, 'AAPL')
    print(f"OK Added {n_bars} signals\n")
    
    # Step 5: Join all sources
    print("[STEP 5] Deterministically join all sources")
    print("-" * 80)
    
    builder.join_all_sources()
    print(f"OK Joined {len(builder.joined_df)} symbols\n")
    
    # Step 6: Handle missing data
    print("[STEP 6] Handle missing data")
    print("-" * 80)
    
    builder.handle_missing_data()
    print(f"OK Missing data handled\n")
    
    # Step 7: Build training rows
    print("[STEP 7] Build ML training rows")
    print("-" * 80)
    
    training_rows = builder.build_training_rows()
    print(f"OK Created {len(training_rows)} rows\n")
    
    # Step 8: Create batches
    print("[STEP 8] Create training batches")
    print("-" * 80)
    
    batches = builder.create_batches(batch_size=16)
    print(f"OK Created {len(batches)} batches\n")
    
    # Step 9: Split dataset
    print("[STEP 9] Split into train/val/test")
    print("-" * 80)
    
    splits = builder.split_dataset(train_pct=0.7, val_pct=0.15)
    print(f"OK Train: {len(splits['train'])} Val: {len(splits['val'])} Test: {len(splits['test'])}\n")
    
    # Step 10: Export
    print("[STEP 10] Export dataset")
    print("-" * 80)
    
    export_result = builder.export_dataset('sample_trading_dataset', format='csv')
    print(f"OK Exported to: {export_result.get('data_path')}\n")
    
    print("="*80)
    print("SUCCESS - Dataset ready for ML training!")
    print("="*80 + "\n")


if __name__ == '__main__':
    try:
        main()
    except Exception as e:
        print(f"\nERROR: {str(e)}")
        import traceback
        traceback.print_exc()

