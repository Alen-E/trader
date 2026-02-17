"""
Model registry with approval gates.

Acts as firewall between AI and trading system.
Only APPROVED models can be deployed.
"""

from typing import Dict, List, Optional, Tuple
from enum import Enum
from dataclasses import dataclass, field, asdict
from datetime import datetime, timedelta, timezone
from pathlib import Path
import json
import hashlib


class ApprovalStatus(Enum):
    """Model approval lifecycle states."""
    
    TRAINED = "trained"           # Just trained
    VALIDATED = "validated"       # Passed validation
    APPROVED = "approved"         # Approved for deployment
    REJECTED = "rejected"         # Failed approval
    DEPRECATED = "deprecated"     # Superseded by newer model
    REVOKED = "revoked"          # Revoked after issues found


@dataclass
class ModelApproval:
    """Approval record for a model.
    
    Attributes:
        model_id: Unique model identifier
        status: Current approval status
        created_at: When model was trained
        approved_at: When approved (if approved)
        approver: Person/system that approved
        gate_results: Results of validation gates
        notes: Approval notes/reasoning
        deployment_ready: Whether ready for live use
    """
    
    model_id: str
    status: ApprovalStatus
    created_at: datetime
    approved_at: Optional[datetime] = None
    approver: str = "system"
    gate_results: Dict[str, bool] = field(default_factory=dict)
    notes: str = ""
    deployment_ready: bool = False
    
    def to_dict(self) -> Dict:
        """Convert to dictionary."""
        data = asdict(self)
        data['status'] = self.status.value
        data['created_at'] = self.created_at.isoformat()
        if self.approved_at:
            data['approved_at'] = self.approved_at.isoformat()
        return data


class ModelRegistry:
    """Central registry for trained models.
    
    Firewalls AI from trading system:
    - Only APPROVED models can be loaded
    - All access is logged
    - Failed models are tracked
    """
    
    def __init__(self, storage_dir: str = "model_registry"):
        """Initialize registry.
        
        Args:
            storage_dir: Directory to store model artifacts
        """
        self.storage_dir = Path(storage_dir)
        self.storage_dir.mkdir(parents=True, exist_ok=True)
        
        self.models: Dict[str, ModelApproval] = {}
        self.access_log: List[Dict] = []
        
        # Load existing models
        self._load_registry()
    
    def _get_model_artifact_path(self, model_id: str) -> Path:
        """Get storage path for model artifact.
        
        Args:
            model_id: Model identifier
        
        Returns:
            Path to model directory
        """
        return self.storage_dir / model_id
    
    def register_model(
        self,
        model_id: str,
        artifact,
        gate_results: Dict[str, bool],
        all_gates_passed: bool,
        notes: str = ""
    ) -> ModelApproval:
        """Register a newly trained model.
        
        Args:
            model_id: Unique model ID
            artifact: Model artifact object
            gate_results: Results from validation gates
            all_gates_passed: Whether all gates passed
            notes: Additional notes
        
        Returns:
            ModelApproval object
        """
        # Determine initial status
        if all_gates_passed:
            status = ApprovalStatus.VALIDATED
            approved_at = datetime.now(timezone.utc)
            deployment_ready = True
        else:
            status = ApprovalStatus.VALIDATED
            approved_at = None
            deployment_ready = False
        
        approval = ModelApproval(
            model_id=model_id,
            status=status,
            created_at=datetime.now(timezone.utc),
            approved_at=approved_at,
            gate_results=gate_results,
            notes=notes,
            deployment_ready=deployment_ready
        )
        
        # Save artifact
        artifact_path = self._get_model_artifact_path(model_id)
        artifact.save(str(artifact_path))
        
        # Record in registry
        self.models[model_id] = approval
        self._save_registry()
        
        return approval
    
    def approve_model(
        self,
        model_id: str,
        approver: str = "system",
        notes: str = ""
    ) -> bool:
        """Manually approve a validated model for deployment.
        
        Args:
            model_id: Model to approve
            approver: Approving authority
            notes: Approval notes
        
        Returns:
            True if approved, False if already in final state
        """
        if model_id not in self.models:
            raise ValueError(f"Model {model_id} not found")
        
        approval = self.models[model_id]
        
        if approval.status in [ApprovalStatus.APPROVED, ApprovalStatus.REJECTED, ApprovalStatus.REVOKED]:
            return False  # Can't re-approve final states
        
        approval.status = ApprovalStatus.APPROVED
        approval.approved_at = datetime.now(timezone.utc)
        approval.approver = approver
        approval.notes = notes
        approval.deployment_ready = True
        
        self._save_registry()
        return True
    
    def reject_model(
        self,
        model_id: str,
        reason: str = ""
    ) -> bool:
        """Reject a model (won't be deployed).
        
        Args:
            model_id: Model to reject
            reason: Reason for rejection
        
        Returns:
            True if rejected, False if already in final state
        """
        if model_id not in self.models:
            raise ValueError(f"Model {model_id} not found")
        
        approval = self.models[model_id]
        
        if approval.status in [ApprovalStatus.APPROVED, ApprovalStatus.REJECTED, ApprovalStatus.REVOKED]:
            return False
        
        approval.status = ApprovalStatus.REJECTED
        approval.notes = reason
        approval.deployment_ready = False
        
        self._save_registry()
        return True
    
    def revoke_model(self, model_id: str, reason: str = "") -> bool:
        """Revoke a previously approved model (e.g., found issues).
        
        Args:
            model_id: Model to revoke
            reason: Reason for revocation
        
        Returns:
            True if revoked, False if in wrong state
        """
        if model_id not in self.models:
            raise ValueError(f"Model {model_id} not found")
        
        approval = self.models[model_id]
        
        if approval.status != ApprovalStatus.APPROVED:
            return False  # Can only revoke approved models
        
        approval.status = ApprovalStatus.REVOKED
        approval.notes = reason
        approval.deployment_ready = False
        
        self._save_registry()
        return True
    
    def get_deployable_models(self) -> Dict[str, ModelApproval]:
        """Get all models ready for deployment.
        
        Returns:
            Dict of deployable models
        """
        return {
            model_id: approval
            for model_id, approval in self.models.items()
            if approval.deployment_ready and approval.status == ApprovalStatus.APPROVED
        }
    
    def load_model(self, model_id: str):
        """Load approved model artifact.
        
        Args:
            model_id: Model ID to load
        
        Returns:
            Model artifact object
        
        Raises:
            ValueError if model not approved
        """
        if model_id not in self.models:
            raise ValueError(f"Model {model_id} not found in registry")
        
        approval = self.models[model_id]
        
        if not approval.deployment_ready:
            raise ValueError(
                f"Model {model_id} not approved for deployment. "
                f"Status: {approval.status.value}"
            )
        
        # Import here to avoid circular imports
        from ai_training.models.base import ModelArtifact
        
        artifact_path = self._get_model_artifact_path(model_id)
        artifact = ModelArtifact.load(str(artifact_path))
        
        # Log access
        self.access_log.append({
            'timestamp': datetime.now(timezone.utc).isoformat(),
            'model_id': model_id,
            'action': 'load',
        })
        
        return artifact
    
    def get_model_status(self, model_id: str) -> Optional[ModelApproval]:
        """Get approval status of model.
        
        Args:
            model_id: Model ID
        
        Returns:
            ModelApproval object or None
        """
        return self.models.get(model_id)
    
    def list_models(self, status: Optional[ApprovalStatus] = None) -> List[str]:
        """List models, optionally filtered by status.
        
        Args:
            status: Optional status to filter by
        
        Returns:
            List of model IDs
        """
        if status is None:
            return list(self.models.keys())
        
        return [
            model_id for model_id, approval in self.models.items()
            if approval.status == status
        ]
    
    def _save_registry(self) -> None:
        """Save registry to disk."""
        registry_data = {
            'models': {
                model_id: approval.to_dict()
                for model_id, approval in self.models.items()
            },
            'saved_at': datetime.now(timezone.utc).isoformat(),
        }
        
        with open(self.storage_dir / 'registry.json', 'w') as f:
            json.dump(registry_data, f, indent=2)
    
    def _load_registry(self) -> None:
        """Load registry from disk."""
        registry_path = self.storage_dir / 'registry.json'
        
        if not registry_path.exists():
            return
        
        with open(registry_path, 'r') as f:
            registry_data = json.load(f)
        
        for model_id, approval_data in registry_data.get('models', {}).items():
            # Reconstruct datetime fields
            approval_data['created_at'] = datetime.fromisoformat(approval_data['created_at'])
            if approval_data.get('approved_at'):
                approval_data['approved_at'] = datetime.fromisoformat(approval_data['approved_at'])
            
            # Reconstruct status enum
            approval_data['status'] = ApprovalStatus(approval_data['status'])
            
            self.models[model_id] = ModelApproval(**approval_data)
