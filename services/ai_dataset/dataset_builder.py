"""
Dataset Builder - Main orchestrator for building ML training datasets.
Joins all data sources and produces MLTrainingRow objects.
"""

from datetime import datetime
from typing import Dict, List, Optional, Any, Tuple
import pandas as pd
import numpy as np

from .ml_training_row import MLTrainingRow, MLDatasetBatch
from .data_joiners import DeterministicJoiner, SymbolAwareJoiner, RollingWindowJoiner
from .missing_data_handler import MissingDataHandler, ImputationStrategy, FeatureQualityScorer
from .exporters import DatasetExporter, DatasetStatistics


class DatasetBuilder:
    """
    Main dataset builder orchestrating all components.
    Joins multiple data sources and produces ML training datasets.
    """
    
    def __init__(
        self,
        join_method: str = "nearest",
        tolerance_seconds: int = 60,
        min_completeness: float = 0.8,
        output_dir: str = "./datasets",
    ):
        """
        Initialize builder.
        
        Args:
            join_method: Time-alignment method ('nearest', 'exact', etc.)
            tolerance_seconds: Max seconds difference for joins
            min_completeness: Minimum data completeness (0-1)
            output_dir: Directory for exports
        """
        self.joiner = SymbolAwareJoiner(join_method, tolerance_seconds)
        self.missing_handler = MissingDataHandler(min_completeness=min_completeness)
        self.exporter = DatasetExporter(output_dir)
        self.min_completeness = min_completeness
        
        # Data storage
        self.bars_df: Dict[str, pd.DataFrame] = {}
        self.indicators_df: Dict[str, pd.DataFrame] = {}
        self.signals_df: Dict[str, pd.DataFrame] = {}
        self.outcomes_df: Dict[str, pd.DataFrame] = {}
        self.regime_df: Dict[str, pd.DataFrame] = {}
        
        self.joined_df: Dict[str, pd.DataFrame] = {}
        self.training_rows: List[MLTrainingRow] = []
    
    def add_market_bars(
        self,
        df: pd.DataFrame,
        symbol: str = "ALL",
    ) -> None:
        """
        Add market bars data.
        
        Expected columns: timestamp, open, high, low, close, volume
        """
        if "timestamp" not in df.columns:
            raise ValueError("DataFrame must have 'timestamp' column")
        
        df = df.copy()
        df['timestamp'] = pd.to_datetime(df['timestamp'])
        self.bars_df[symbol] = df.sort_values('timestamp')
        print(f"[OK] Added {len(df)} market bars for {symbol}")
    
    def add_indicators(
        self,
        df: pd.DataFrame,
        symbol: str = "ALL",
    ) -> None:
        """
        Add indicator snapshots.
        
        Expected columns: timestamp, [indicator columns]
        """
        if "timestamp" not in df.columns:
            raise ValueError("DataFrame must have 'timestamp' column")
        
        df = df.copy()
        df['timestamp'] = pd.to_datetime(df['timestamp'])
        self.indicators_df[symbol] = df.sort_values('timestamp')
        print(f"[OK] Added {len(df)} indicator snapshots for {symbol}")
    
    def add_strategy_signals(
        self,
        df: pd.DataFrame,
        symbol: str = "ALL",
    ) -> None:
        """Add strategy signals."""
        if "timestamp" not in df.columns:
            raise ValueError("DataFrame must have 'timestamp' column")
        
        df = df.copy()
        df['timestamp'] = pd.to_datetime(df['timestamp'])
        self.signals_df[symbol] = df.sort_values('timestamp')
        print(f"[OK] Added {len(df)} strategy signals for {symbol}")
    
    def add_trade_outcomes(
        self,
        df: pd.DataFrame,
        symbol: str = "ALL",
    ) -> None:
        """Add trade outcomes and returns."""
        if "timestamp" not in df.columns:
            raise ValueError("DataFrame must have 'timestamp' column")
        
        df = df.copy()
        df['timestamp'] = pd.to_datetime(df['timestamp'])
        self.outcomes_df[symbol] = df.sort_values('timestamp')
        print(f"[OK] Added {len(df)} trade outcomes for {symbol}")
    
    def add_market_regime(
        self,
        df: pd.DataFrame,
        symbol: str = "ALL",
    ) -> None:
        """Add market regime labels."""
        if "timestamp" not in df.columns:
            raise ValueError("DataFrame must have 'timestamp' column")
        
        df = df.copy()
        df['timestamp'] = pd.to_datetime(df['timestamp'])
        self.regime_df[symbol] = df.sort_values('timestamp')
        print(f"[OK] Added {len(df)} market regime labels for {symbol}")
    
    def join_all_sources(self) -> Dict[str, pd.DataFrame]:
        """
        Join all data sources using deterministic time alignment.
        
        Returns:
            Dict of symbol -> joined DataFrame
        """
        print("\n" + "="*60)
        print("JOINING DATA SOURCES")
        print("="*60)
        
        # Join all sources
        self.joined_df = self.joiner.join_by_symbol(
            self.bars_df,
            self.indicators_df,
            self.signals_df,
            self.outcomes_df,
            self.regime_df,
        )
        
        for symbol, df in self.joined_df.items():
            print(f"[OK] Joined {symbol}: {len(df)} rows, {len(df.columns)} columns")
        
        return self.joined_df
    
    def handle_missing_data(
        self,
        strategies: Dict[str, ImputationStrategy] = None,
        target_columns: List[str] = None,
    ) -> Dict[str, Tuple[pd.DataFrame, Dict[str, Any]]]:
        """
        Handle missing data across all joined DataFrames.
        
        Returns:
            Dict of symbol -> (clean_df, metadata)
        """
        print("\n" + "="*60)
        print("HANDLING MISSING DATA")
        print("="*60)
        
        clean_dfs = {}
        metadata = {}
        
        for symbol, df in self.joined_df.items():
            analysis = self.missing_handler.analyze_missing_data(df)
            print(f"\n{symbol} - Before handling:")
            print(f"  Shape: {df.shape}")
            print(f"  Missing: {analysis['missing_percentage']:.2f}%")
            
            clean_df, handle_metadata = self.missing_handler.handle_missing_safely(
                df,
                strategies=strategies,
                min_completeness=self.min_completeness,
                drop_rows_with_target_missing=True,
                target_columns=target_columns,
            )
            
            print(f"\n{symbol} - After handling:")
            print(f"  Shape: {clean_df.shape}")
            print(f"  Rows removed: {handle_metadata['rows_dropped_completeness']}")
            
            clean_dfs[symbol] = clean_df
            metadata[symbol] = handle_metadata
        
        self.joined_df = clean_dfs
        return clean_dfs, metadata
    
    def build_training_rows(
        self,
        feature_prefix_mapping: Dict[str, str] = None,
    ) -> List[MLTrainingRow]:
        """
        Build MLTrainingRow objects from joined data.
        
        Args:
            feature_prefix_mapping: Map column prefixes to feature categories
        
        Returns:
            List of MLTrainingRow objects
        """
        print("\n" + "="*60)
        print("BUILDING TRAINING ROWS")
        print("="*60)
        
        feature_mapping = feature_prefix_mapping or {
            "mkt_": "market_features",
            "ind_": "indicators",
            "sig_": "strategy_signals",
            "pos_": "position_features",
            "risk_": "risk_features",
        }
        
        self.training_rows = []
        row_id_counter = 0
        
        for symbol, df in self.joined_df.items():
            for idx, row in df.iterrows():
                row_id_counter += 1
                timestamp = pd.to_datetime(row['timestamp'])
                
                # Create MLTrainingRow
                train_row = MLTrainingRow(
                    row_id=f"row_{row_id_counter:06d}",
                    timestamp=timestamp,
                    symbol=symbol,
                )
                
                # Categorize features
                for col_name, col_value in row.items():
                    if pd.isna(col_value):
                        continue
                    
                    col_str = str(col_name).lower()
                    
                    # Map column to feature category
                    if col_str.startswith("mkt_") or col_str in ["open", "high", "low", "close", "volume"]:
                        train_row.market_features[col_name] = float(col_value)
                    elif col_str.startswith("ind_") or col_str.startswith("rsi") or col_str.startswith("macd"):
                        train_row.indicators[col_name] = float(col_value)
                    elif col_str.startswith("sig_") or col_str.startswith("signal"):
                        train_row.strategy_signals[col_name] = float(col_value)
                    elif col_str.startswith("pos_"):
                        train_row.position_features[col_name] = float(col_value)
                    elif col_str.startswith("risk_"):
                        train_row.risk_features[col_name] = float(col_value)
                    elif col_name == "market_regime":
                        train_row.market_regime = str(col_value)
                    elif col_name == "regime_confidence":
                        train_row.regime_confidence = float(col_value)
                    elif col_name in ["trade_outcome", "price_direction"]:
                        setattr(train_row, col_name, str(col_value))
                    elif col_name in ["return_1d", "return_5d"]:
                        setattr(train_row, col_name, float(col_value))
                    elif col_name == "reward_signal":
                        train_row.reward_signal = float(col_value)
                
                # Calculate quality score
                train_row.feature_completeness = FeatureQualityScorer.score_row_quality(row)
                
                self.training_rows.append(train_row)
        
        print(f"[OK] Built {len(self.training_rows)} training rows")
        
        return self.training_rows
    
    def create_batches(
        self,
        batch_size: int = 32,
    ) -> List[MLDatasetBatch]:
        """
        Create batches of training rows.
        
        Args:
            batch_size: Size of each batch
        
        Returns:
            List of MLDatasetBatch objects
        """
        batches = []
        
        for i in range(0, len(self.training_rows), batch_size):
            batch_rows = self.training_rows[i:i+batch_size]
            batch = MLDatasetBatch(
                batch_id=f"batch_{len(batches):04d}",
                rows=batch_rows,
            )
            batches.append(batch)
        
        print(f"[OK] Created {len(batches)} batches (size={batch_size})")
        
        return batches
    
    def to_dataframe(self) -> pd.DataFrame:
        """
        Convert training rows to DataFrame.
        
        Returns:
            DataFrame with all rows (dict columns flattened)
        """
        rows_dicts = [row.to_dict() for row in self.training_rows]
        df = pd.DataFrame(rows_dicts)
        
        # Flatten dict columns into individual feature columns
        dict_columns = ['market_features', 'indicators', 'strategy_signals', 
                       'position_features', 'risk_features']
        
        for col in dict_columns:
            if col in df.columns:
                # Expand dict column into separate columns
                expanded = pd.json_normalize(df[col])
                # Prefix columns with category
                prefix = col.split('_')[0]  # 'market', 'indicator', etc.
                expanded.columns = [f"{prefix}_{c}" for c in expanded.columns]
                # Add to dataframe and drop original
                for new_col in expanded.columns:
                    df[new_col] = expanded[new_col]
                df = df.drop(col, axis=1)
        
        return df
    
    def export_dataset(
        self,
        filename_base: str = "dataset",
        format: str = "parquet",
        with_metadata: bool = True,
    ) -> Dict[str, Any]:
        """
        Export dataset to file.
        
        Args:
            filename_base: Base filename
            format: 'parquet' or 'csv'
            with_metadata: Include metadata file
        
        Returns:
            Dict with export information
        """
        print("\n" + "="*60)
        print("EXPORTING DATASET")
        print("="*60)
        
        df = self.to_dataframe()
        
        metadata = {
            "total_rows": len(df),
            "total_columns": len(df.columns),
            "symbols": df['symbol'].unique().tolist(),
            "timestamp_range": {
                "start": df['timestamp'].min(),
                "end": df['timestamp'].max(),
            },
            "stats": DatasetStatistics.compute_dataset_stats(df),
        }
        
        if with_metadata:
            result = self.exporter.export_with_metadata(
                df,
                filename_base,
                metadata,
                format=format,
            )
        else:
            if format == "parquet":
                path = self.exporter.export_to_parquet(df, f"{filename_base}.parquet")
            else:
                path = self.exporter.export_to_csv(df, f"{filename_base}.csv")
            result = {"data": path}
        
        print(f"\n[OK] Export complete!")
        DatasetStatistics.print_dataset_summary(df)
        
        return result
    
    def split_dataset(
        self,
        train_pct: float = 0.7,
        val_pct: float = 0.15,
        test_pct: float = 0.15,
        shuffle: bool = True,
    ) -> Dict[str, pd.DataFrame]:
        """
        Split dataset into train/val/test.
        
        Args:
            train_pct: Training set percentage
            val_pct: Validation set percentage
            test_pct: Test set percentage
            shuffle: Whether to shuffle before split
        
        Returns:
            Dict of split -> DataFrame
        """
        df = self.to_dataframe()
        
        if shuffle:
            df = df.sample(frac=1, random_state=42).reset_index(drop=True)
        
        n = len(df)
        train_end = int(n * train_pct)
        val_end = int(n * (train_pct + val_pct))
        
        splits = {
            "train": df[:train_end],
            "val": df[train_end:val_end],
            "test": df[val_end:],
        }
        
        print(f"\n[OK] Split dataset:")
        for split_name, split_df in splits.items():
            print(f"  {split_name}: {len(split_df)} rows ({len(split_df)/n*100:.1f}%)")
        
        return splits
    
    def export_splits(
        self,
        train_pct: float = 0.7,
        val_pct: float = 0.15,
        test_pct: float = 0.15,
        format: str = "parquet",
    ) -> Dict[str, str]:
        """
        Split and export dataset to separate files.
        
        Args:
            train_pct: Training percentage
            val_pct: Validation percentage
            test_pct: Test percentage
            format: Export format
        
        Returns:
            Dict of split -> filepath
        """
        splits = self.split_dataset(train_pct, val_pct, test_pct)
        
        print("\n" + "="*60)
        print("EXPORTING SPLITS")
        print("="*60)
        
        results = {}
        for split_name, split_df in splits.items():
            if format == "parquet":
                path = self.exporter.export_to_parquet(
                    split_df,
                    f"dataset_{split_name}.parquet",
                )
            else:
                path = self.exporter.export_to_csv(
                    split_df,
                    f"dataset_{split_name}.csv",
                )
            results[split_name] = str(path)
        
        return results
