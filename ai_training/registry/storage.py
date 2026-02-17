"""
Registry storage and artifact management.
"""

from typing import Dict, Any, Optional
from pathlib import Path
import json
import pickle


class RegistryStorage:
    """Manages storage of model artifacts and metadata.
    
    Handles:
    - Saving/loading model binaries
    - Saving/loading feature transformers
    - Metadata persistence
    - Dataset fingerprints
    """
    
    def __init__(self, base_dir: str = "model_registry"):
        """Initialize storage.
        
        Args:
            base_dir: Base directory for registry
        """
        self.base_dir = Path(base_dir)
        self.base_dir.mkdir(parents=True, exist_ok=True)
    
    def get_model_path(self, model_id: str) -> Path:
        """Get directory path for model artifact.
        
        Args:
            model_id: Model identifier
        
        Returns:
            Path to model directory
        """
        path = self.base_dir / model_id
        path.mkdir(parents=True, exist_ok=True)
        return path
    
    def save_artifact(
        self,
        model_id: str,
        model,
        feature_transformer,
        metadata: Dict[str, Any]
    ) -> str:
        """Save model artifact completely.
        
        Args:
            model_id: Model identifier
            model: Trained model object
            feature_transformer: Fitted feature transformer
            metadata: Model metadata
        
        Returns:
            Path where artifact was saved
        """
        artifact_dir = self.get_model_path(model_id)
        
        # Save model
        with open(artifact_dir / 'model.pkl', 'wb') as f:
            pickle.dump(model, f)
        
        # Save transformer
        if feature_transformer:
            with open(artifact_dir / 'transformer.pkl', 'wb') as f:
                pickle.dump(feature_transformer, f)
        
        # Save metadata
        with open(artifact_dir / 'metadata.json', 'w') as f:
            json.dump(metadata, f, indent=2)
        
        return str(artifact_dir)
    
    def load_artifact(self, model_id: str) -> Dict[str, Any]:
        """Load complete model artifact.
        
        Args:
            model_id: Model identifier
        
        Returns:
            Dict with keys: 'model', 'transformer', 'metadata'
        """
        artifact_dir = self.get_model_path(model_id)
        
        # Load model
        with open(artifact_dir / 'model.pkl', 'rb') as f:
            model = pickle.load(f)
        
        # Load transformer
        transformer = None
        transformer_path = artifact_dir / 'transformer.pkl'
        if transformer_path.exists():
            with open(transformer_path, 'rb') as f:
                transformer = pickle.load(f)
        
        # Load metadata
        with open(artifact_dir / 'metadata.json', 'r') as f:
            metadata = json.load(f)
        
        return {
            'model': model,
            'transformer': transformer,
            'metadata': metadata,
        }
    
    def exists(self, model_id: str) -> bool:
        """Check if model artifact exists.
        
        Args:
            model_id: Model identifier
        
        Returns:
            True if exists
        """
        return (self.base_dir / model_id).exists()
    
    def get_metadata(self, model_id: str) -> Dict[str, Any]:
        """Get metadata without loading model binary.
        
        Args:
            model_id: Model identifier
        
        Returns:
            Metadata dictionary
        """
        metadata_path = self.base_dir / model_id / 'metadata.json'
        
        if not metadata_path.exists():
            raise ValueError(f"Model {model_id} not found")
        
        with open(metadata_path, 'r') as f:
            return json.load(f)
    
    def list_models(self) -> list:
        """List all stored models.
        
        Returns:
            List of model IDs
        """
        return [d.name for d in self.base_dir.iterdir() if d.is_dir()]
