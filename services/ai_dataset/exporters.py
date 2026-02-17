"""
Dataset Exporters - Export ML training datasets to Parquet and CSV.
"""

from pathlib import Path
from typing import Dict, List, Optional, Any
import pandas as pd
import json
from datetime import datetime


class DatasetExporter:
    """Export datasets to various formats."""
    
    def __init__(self, output_dir: str = "."):
        """
        Initialize exporter.
        
        Args:
            output_dir: Directory for output files
        """
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)
    
    def export_to_parquet(
        self,
        df: pd.DataFrame,
        filename: str,
        compression: str = "snappy",
        index: bool = False,
    ) -> Path:
        """
        Export DataFrame to Parquet format.
        
        Advantages:
        - Columnar storage
        - Efficient compression
        - Type preservation
        - Good for ML pipelines
        
        Args:
            df: DataFrame to export
            filename: Output filename
            compression: Compression codec ('snappy', 'gzip', 'brotli')
            index: Whether to write index
        
        Returns:
            Path to exported file
        """
        filepath = self.output_dir / filename
        
        df.to_parquet(
            filepath,
            compression=compression,
            index=index,
            engine='pyarrow',
        )
        
        print(f"✓ Exported to Parquet: {filepath}")
        print(f"  Size: {filepath.stat().st_size / 1024 / 1024:.2f} MB")
        print(f"  Rows: {len(df)}")
        print(f"  Columns: {len(df.columns)}")
        
        return filepath
    
    def export_to_csv(
        self,
        df: pd.DataFrame,
        filename: str,
        compression: Optional[str] = None,
        index: bool = False,
    ) -> Path:
        """
        Export DataFrame to CSV format.
        
        Advantages:
        - Universal format
        - Human-readable
        - Good for data inspection
        
        Args:
            df: DataFrame to export
            filename: Output filename
            compression: Compression ('infer', 'gzip', 'bz2', 'zip', 'xz')
            index: Whether to write index
        
        Returns:
            Path to exported file
        """
        filepath = self.output_dir / filename
        
        df.to_csv(
            filepath,
            index=index,
            compression=compression,
        )
        
        print(f"✓ Exported to CSV: {filepath}")
        print(f"  Size: {filepath.stat().st_size / 1024 / 1024:.2f} MB")
        print(f"  Rows: {len(df)}")
        print(f"  Columns: {len(df.columns)}")
        
        return filepath
    
    def export_split_parquet(
        self,
        df: pd.DataFrame,
        split_column: str = "split",
        prefix: str = "dataset",
        compression: str = "snappy",
    ) -> Dict[str, Path]:
        """
        Export DataFrame split by column (e.g., train/val/test).
        
        Args:
            df: DataFrame to export
            split_column: Column defining splits
            prefix: Prefix for output files
            compression: Compression codec
        
        Returns:
            Dict of split -> filepath
        """
        results = {}
        
        for split in df[split_column].unique():
            split_df = df[df[split_column] == split]
            filename = f"{prefix}_{split}.parquet"
            
            path = self.export_to_parquet(
                split_df,
                filename,
                compression=compression,
            )
            results[split] = path
        
        return results
    
    def export_with_metadata(
        self,
        df: pd.DataFrame,
        filename_base: str,
        metadata: Dict[str, Any],
        format: str = "parquet",
    ) -> Dict[str, Path]:
        """
        Export dataset with metadata JSON file.
        
        Args:
            df: DataFrame to export
            filename_base: Base filename (without extension)
            metadata: Metadata dictionary
            format: Export format ('parquet', 'csv')
        
        Returns:
            Dict with 'data' and 'metadata' paths
        """
        results = {}
        
        # Export data
        if format == "parquet":
            data_ext = ".parquet"
            data_path = self.export_to_parquet(df, f"{filename_base}{data_ext}")
        else:
            data_ext = ".csv"
            data_path = self.export_to_csv(df, f"{filename_base}{data_ext}")
        
        results["data"] = data_path
        
        # Export metadata
        metadata_file = filename_base + ".metadata.json"
        metadata_path = self.output_dir / metadata_file
        
        # Add timestamp
        metadata["exported_at"] = datetime.utcnow().isoformat()
        metadata["export_format"] = format
        metadata["data_shape"] = {
            "rows": len(df),
            "columns": len(df.columns),
        }
        metadata["columns"] = df.columns.tolist()
        metadata["dtypes"] = {col: str(dtype) for col, dtype in df.dtypes.items()}
        
        with open(metadata_path, "w") as f:
            json.dump(metadata, f, indent=2, default=str)
        
        print(f"✓ Exported metadata: {metadata_path}")
        results["metadata"] = metadata_path
        
        return results
    
    def export_batch_datasets(
        self,
        datasets: Dict[str, pd.DataFrame],
        format: str = "parquet",
        compression: Optional[str] = None,
    ) -> Dict[str, Path]:
        """
        Export multiple datasets at once.
        
        Args:
            datasets: Dict of name -> DataFrame
            format: Export format ('parquet', 'csv')
            compression: Compression setting
        
        Returns:
            Dict of name -> filepath
        """
        results = {}
        
        for name, df in datasets.items():
            if format == "parquet":
                path = self.export_to_parquet(
                    df,
                    f"{name}.parquet",
                    compression=compression or "snappy",
                )
            else:
                path = self.export_to_csv(
                    df,
                    f"{name}.csv",
                    compression=compression,
                )
            
            results[name] = path
        
        return results
    
    @staticmethod
    def read_parquet(filepath: str) -> pd.DataFrame:
        """Read Parquet file."""
        return pd.read_parquet(filepath)
    
    @staticmethod
    def read_csv(filepath: str) -> pd.DataFrame:
        """Read CSV file."""
        return pd.read_csv(filepath)


class DatasetStatistics:
    """Compute statistics on exported datasets."""
    
    @staticmethod
    def compute_dataset_stats(df: pd.DataFrame) -> Dict[str, Any]:
        """Compute comprehensive dataset statistics."""
        stats = {
            "shape": {"rows": len(df), "columns": len(df.columns)},
            "memory_usage": {
                "total_mb": df.memory_usage(deep=True).sum() / 1024 / 1024,
                "by_column": {
                    col: mb for col, mb in (df.memory_usage(deep=True) / 1024 / 1024).items()
                },
            },
            "columns": {},
            "missing": {
                "total_cells": int(df.isnull().sum().sum()),
                "percentage": float((df.isnull().sum().sum() / (len(df) * len(df.columns))) * 100),
                "by_column": {col: int(count) for col, count in df.isnull().sum().items()},
            },
            "duplicates": {
                "total_rows": int(df.duplicated().sum()),
                "percentage": float((df.duplicated().sum() / len(df)) * 100),
            },
        }
        
        # Per-column statistics
        numeric_cols = df.select_dtypes(include=['number']).columns
        for col in numeric_cols:
            stats["columns"][col] = {
                "dtype": str(df[col].dtype),
                "missing": int(df[col].isnull().sum()),
                "unique": int(df[col].nunique()),
                "mean": float(df[col].mean()) if df[col].notna().any() else None,
                "std": float(df[col].std()) if df[col].notna().any() else None,
                "min": float(df[col].min()) if df[col].notna().any() else None,
                "max": float(df[col].max()) if df[col].notna().any() else None,
                "q25": float(df[col].quantile(0.25)) if df[col].notna().any() else None,
                "q50": float(df[col].quantile(0.50)) if df[col].notna().any() else None,
                "q75": float(df[col].quantile(0.75)) if df[col].notna().any() else None,
            }
        
        return stats
    
    @staticmethod
    def print_dataset_summary(df: pd.DataFrame) -> None:
        """Print human-readable dataset summary."""
        stats = DatasetStatistics.compute_dataset_stats(df)
        
        print("\n" + "="*60)
        print("DATASET SUMMARY")
        print("="*60)
        print(f"Shape: {stats['shape']['rows']} rows × {stats['shape']['columns']} columns")
        print(f"Memory: {stats['memory_usage']['total_mb']:.2f} MB")
        print(f"Missing: {stats['missing']['total_cells']} cells ({stats['missing']['percentage']:.2f}%)")
        print(f"Duplicates: {stats['duplicates']['total_rows']} rows ({stats['duplicates']['percentage']:.2f}%)")
        print("="*60 + "\n")
