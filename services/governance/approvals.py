"""Approval workflows for critical operations."""

from enum import Enum
from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional, List
from uuid import uuid4


class ApprovalStatus(str, Enum):
    """Approval workflow status."""

    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"
    CANCELLED = "cancelled"


class ApprovalType(str, Enum):
    """Types of approvals required."""

    STRATEGY_ACTIVATION = "strategy_activation"
    RISK_OVERRIDE = "risk_override"
    LIVE_DEPLOYMENT = "live_deployment"
    CONFIG_CHANGE = "config_change"


@dataclass
class ApprovalRequest:
    """Approval request."""

    request_id: str = field(default_factory=lambda: str(uuid4()))
    approval_type: ApprovalType = field(default=ApprovalType.STRATEGY_ACTIVATION)
    status: ApprovalStatus = field(default=ApprovalStatus.PENDING)
    requested_by: str = ""
    description: str = ""
    metadata: dict = field(default_factory=dict)
    created_at: datetime = field(default_factory=datetime.utcnow)
    approved_by: Optional[str] = None
    approval_comment: Optional[str] = None
    approved_at: Optional[datetime] = None

    def approve(self, approver: str, comment: str = "") -> None:
        """Approve request.

        Args:
            approver: User approving the request.
            comment: Approval comment.
        """
        self.status = ApprovalStatus.APPROVED
        self.approved_by = approver
        self.approval_comment = comment
        self.approved_at = datetime.utcnow()

    def reject(self, rejector: str, comment: str = "") -> None:
        """Reject request.

        Args:
            rejector: User rejecting the request.
            comment: Rejection comment.
        """
        self.status = ApprovalStatus.REJECTED
        self.approved_by = rejector
        self.approval_comment = comment
        self.approved_at = datetime.utcnow()

    def is_approved(self) -> bool:
        """Check if request is approved.

        Returns:
            True if approved.
        """
        return self.status == ApprovalStatus.APPROVED


class ApprovalManager:
    """Manager for approval workflows."""

    def __init__(self):
        """Initialize approval manager."""
        self.pending_approvals: dict = {}

    def request_approval(
        self,
        approval_type: ApprovalType,
        requested_by: str,
        description: str,
        metadata: dict = None,
    ) -> ApprovalRequest:
        """Request approval.

        Args:
            approval_type: Type of approval.
            requested_by: User requesting approval.
            description: Request description.
            metadata: Additional metadata.

        Returns:
            ApprovalRequest instance.
        """
        request = ApprovalRequest(
            approval_type=approval_type,
            requested_by=requested_by,
            description=description,
            metadata=metadata or {},
        )
        self.pending_approvals[request.request_id] = request
        return request

    def get_pending_approvals(self) -> List[ApprovalRequest]:
        """Get all pending approvals.

        Returns:
            List of pending approval requests.
        """
        return [
            req for req in self.pending_approvals.values()
            if req.status == ApprovalStatus.PENDING
        ]

    def approve_request(
        self, request_id: str, approver: str, comment: str = ""
    ) -> bool:
        """Approve a request.

        Args:
            request_id: Request ID.
            approver: Approver user ID.
            comment: Approval comment.

        Returns:
            True if approved successfully.
        """
        if request_id not in self.pending_approvals:
            return False

        request = self.pending_approvals[request_id]
        request.approve(approver, comment)
        return True

    def reject_request(
        self, request_id: str, rejector: str, comment: str = ""
    ) -> bool:
        """Reject a request.

        Args:
            request_id: Request ID.
            rejector: Rejector user ID.
            comment: Rejection comment.

        Returns:
            True if rejected successfully.
        """
        if request_id not in self.pending_approvals:
            return False

        request = self.pending_approvals[request_id]
        request.reject(rejector, comment)
        return True

    def get_request(self, request_id: str) -> Optional[ApprovalRequest]:
        """Get approval request by ID.

        Args:
            request_id: Request ID.

        Returns:
            ApprovalRequest or None.
        """
        return self.pending_approvals.get(request_id)
