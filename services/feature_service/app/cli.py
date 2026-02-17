"""
CLI for feature generation.

Enables config-driven feature generation from command line.

Usage:
    python -m app.cli generate --config config.yaml
    python -m app.cli generate --input data.csv --output features.csv
"""

import sys
import argparse
import logging
import json
import yaml
import pandas as pd
from pathlib import Path
from typing import Optional

from app.config import FeatureConfig
from app.engineer import FeatureEngineer
from app.metrics import ExecutionTimer

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)


def load_config(config_path: str) -> FeatureConfig:
    """
    Load configuration from YAML or JSON.
    
    Args:
        config_path: Path to config file (YAML or JSON)
    
    Returns:
        FeatureConfig instance
    
    Raises:
        ValueError: If config invalid or file not found
    """
    path = Path(config_path)
    
    if not path.exists():
        raise ValueError(f"Config file not found: {config_path}")
    
    try:
        if path.suffix in [".yaml", ".yml"]:
            with open(path, "r") as f:
                config_dict = yaml.safe_load(f)
        elif path.suffix == ".json":
            with open(path, "r") as f:
                config_dict = json.load(f)
        else:
            raise ValueError(f"Unsupported config format: {path.suffix}")
        
        # Extract feature_extraction section if present
        if "feature_extraction" in config_dict:
            feature_config = config_dict["feature_extraction"]
        else:
            feature_config = config_dict
        
        logger.info("Loaded config from %s", config_path)
        
        return FeatureConfig.from_dict(feature_config)
    
    except Exception as e:
        raise ValueError(f"Failed to load config: {e}")


def load_data(input_path: str) -> pd.DataFrame:
    """
    Load OHLCV data from CSV.
    
    Args:
        input_path: Path to CSV file
    
    Returns:
        DataFrame with OHLCV data
    
    Raises:
        ValueError: If file not found or data invalid
    """
    path = Path(input_path)
    
    if not path.exists():
        raise ValueError(f"Input file not found: {input_path}")
    
    try:
        df = pd.read_csv(path)
        logger.info("Loaded %d rows from %s", len(df), input_path)
        return df
    except Exception as e:
        raise ValueError(f"Failed to load data: {e}")


def save_features(
    features_df: pd.DataFrame,
    output_path: str,
    metadata: dict
) -> None:
    """
    Save features to CSV.
    
    Args:
        features_df: Features DataFrame
        output_path: Output CSV path
        metadata: Generation metadata
    """
    path = Path(output_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    
    features_df.to_csv(path, index=False)
    logger.info("Saved %d feature rows to %s", len(features_df), output_path)
    
    # Save metadata as JSON
    metadata_path = path.with_suffix(".json")
    with open(metadata_path, "w") as f:
        json.dump(metadata, f, indent=2, default=str)
    logger.info("Saved metadata to %s", metadata_path)


def cmd_generate(args) -> int:
    """
    Generate features from input data.
    
    Args:
        args: Parsed CLI arguments
    
    Returns:
        Exit code (0 = success, 1 = failure)
    """
    with ExecutionTimer("generate") as timer:
        try:
            # Load config
            if args.config:
                config = load_config(args.config)
                logger.info("Using config: %s", args.config)
            else:
                config = FeatureConfig()
                logger.info("Using default config")
            
            # Load data
            if not args.input:
                raise ValueError("--input is required for generate command")
            
            df = load_data(args.input)
            
            # Generate features
            logger.info("Generating features...")
            engineer = FeatureEngineer(config)
            features_df, metadata = engineer.add_features(df)
            
            # Save output
            output_path = args.output or "features.csv"
            save_features(features_df, output_path, metadata)
            
            # Log summary
            elapsed_ms = timer.get_elapsed_ms()
            logger.info(
                "✓ Feature generation complete: "
                "input=%d output=%d features=%d time=%.1fms",
                metadata.get("input_rows", 0),
                metadata.get("output_rows", 0),
                metadata.get("feature_count", 0),
                elapsed_ms
            )
            
            return 0
        
        except Exception as e:
            logger.error("✗ Feature generation failed: %s", str(e))
            return 1


def cmd_validate_config(args) -> int:
    """
    Validate configuration.
    
    Args:
        args: Parsed CLI arguments
    
    Returns:
        Exit code (0 = valid, 1 = invalid)
    """
    try:
        config = load_config(args.config)
        logger.info("✓ Config is valid")
        logger.info("Config details:")
        logger.info("  EMA periods: %s", config.ema_periods)
        logger.info("  RSI period: %d", config.rsi_period)
        logger.info("  ATR period: %d", config.atr_period)
        logger.info("  Min rows: %d", config.min_rows)
        logger.info("  Feature version: %s", config.feature_version)
        return 0
    except Exception as e:
        logger.error("✗ Config is invalid: %s", str(e))
        return 1


def main():
    """Main CLI entry point."""
    parser = argparse.ArgumentParser(
        description="Feature Service CLI - Config-driven feature generation",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Generate features with default config
  python -m app.cli generate --input candles.csv --output features.csv

  # Generate features with custom config
  python -m app.cli generate \\
    --config config.yaml \\
    --input candles.csv \\
    --output features.csv

  # Validate configuration
  python -m app.cli validate-config --config config.yaml
        """
    )
    
    subparsers = parser.add_subparsers(dest="command", help="Command to run")
    
    # Generate command
    gen_parser = subparsers.add_parser(
        "generate",
        help="Generate features from OHLCV data"
    )
    gen_parser.add_argument(
        "--config",
        type=str,
        help="Path to feature config (YAML or JSON)"
    )
    gen_parser.add_argument(
        "--input",
        type=str,
        required=True,
        help="Path to input OHLCV CSV file"
    )
    gen_parser.add_argument(
        "--output",
        type=str,
        default="features.csv",
        help="Path to output features CSV (default: features.csv)"
    )
    gen_parser.set_defaults(func=cmd_generate)
    
    # Validate config command
    val_parser = subparsers.add_parser(
        "validate-config",
        help="Validate feature configuration"
    )
    val_parser.add_argument(
        "--config",
        type=str,
        required=True,
        help="Path to feature config (YAML or JSON)"
    )
    val_parser.set_defaults(func=cmd_validate_config)
    
    # Parse args
    args = parser.parse_args()
    
    if not args.command:
        parser.print_help()
        return 1
    
    try:
        return args.func(args)
    except Exception as e:
        logger.error("CLI error: %s", str(e))
        return 1


if __name__ == "__main__":
    sys.exit(main())
