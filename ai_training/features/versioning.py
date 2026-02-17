"""
Feature versioning and fingerprinting.

Ensures reproducibility and tracks feature lineage.
"""

import hashlib
import json
from typing import Dict, List, Any
from dataclasses import dataclass
from datetime import datetime, timezone
import pandas as pd


@dataclass
class FeatureVersion:
    """Represents a versioned feature schema.
    
    Attributes:
        version_id: Unique version identifier
        created_at: When this version was created
        features: List of feature names
        descriptions: Feature descriptions
        transformations: List of transformation steps applied
        data_fingerprint: Hash of training data used
        config_hash: Hash of feature configuration
    """
    
    version_id: str
    created_at: datetime
    features: List[str]
    descriptions: Dict[str, str]
    transformations: List[str]
    data_fingerprint: str
    config_hash: str
    
    def to_dict(self) -> Dict:
        """Convert to dictionary."""
        return {
            'version_id': self.version_id,
            'created_at': self.created_at.isoformat(),
            'features': self.features,
            'descriptions': self.descriptions,
            'transformations': self.transformations,
            'data_fingerprint': self.data_fingerprint,
            'config_hash': self.config_hash,
        }


class FeatureVersioning:
    """Manages feature schema versions.
    
    Ensures reproducibility:
    - Every feature set gets a unique hash
    - Feature configs are versioned
    - Data fingerprints track training data lineage
    """
    
    def __init__(self):
        """Initialize versioning system."""
        self.versions: Dict[str, FeatureVersion] = {}
    
    @staticmethod
    def compute_data_fingerprint(X: pd.DataFrame) -> str:
        """Compute deterministic hash of dataset.
        
        Args:
            X: DataFrame to fingerprint
        
        Returns:
            SHA256 hash of data
        """
        # Convert to CSV string and hash
        csv_string = X.to_csv(index=True)
        return hashlib.sha256(csv_string.encode('utf-8')).hexdigest()
    
    @staticmethod
    def compute_config_hash(config: Dict) -> str:
        """Compute deterministic hash of configuration.
        
        Args:
            config: Configuration dictionary
        
        Returns:
            SHA256 hash of config
        """
        config_str = json.dumps(config, sort_keys=True)
        return hashlib.sha256(config_str.encode()).hexdigest()
    
    def register_version(
        self,
        features: List[str],
        config: Dict,
        training_data: pd.DataFrame,
        transformations: List[str] = None,
        descriptions: Dict[str, str] = None
    ) -> FeatureVersion:
        """Register a new feature version.
        
        Args:
            features: List of final feature names
            config: Feature configuration
            training_data: Training data used
            transformations: List of transformation steps
            descriptions: Feature descriptions
        
        Returns:
            FeatureVersion object
        """
        data_fp = self.compute_data_fingerprint(training_data)
        config_hash = self.compute_config_hash(config)
        
        version_id = f"v_{data_fp[:8]}_{config_hash[:8]}"
        
        version = FeatureVersion(
            version_id=version_id,
            created_at=datetime.now(timezone.utc),
            features=features,
            descriptions=descriptions or {},
            transformations=transformations or [],
            data_fingerprint=data_fp,
            config_hash=config_hash
        )
        
        self.versions[version_id] = version
        return version
    
    def get_version(self, version_id: str) -> FeatureVersion:
        """Retrieve a feature version.
        
        Args:
            version_id: Version identifier
        
        Returns:
            FeatureVersion object
        """
        if version_id not in self.versions:
            raise ValueError(f"Version {version_id} not found")
        
        return self.versions[version_id]
    
    def list_versions(self) -> List[FeatureVersion]:
        """List all registered versions.
        
        Returns:
            List of FeatureVersion objects
        """
        return list(self.versions.values())
