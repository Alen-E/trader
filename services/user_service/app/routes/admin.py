"""User Management Routes - Advanced Features."""

import logging
import uuid
import hashlib
import os
from datetime import datetime
from typing import Optional, List

from fastapi import APIRouter, HTTPException, Depends, Header
from sqlalchemy.orm import Session

from app.models import User, APIKey, AuditLog, AuditActionType, UserRole, KYCStatus
from app.schemas import (
    APIKeyCreateRequest,
    APIKeyResponse,
    APIKeyListResponse,
    KYCSubmitRequest,
    KYCStatusResponse,
    AuditLogResponse,
    AuditLogListResponse,
)
from app.auth import verify_jwt_token
from app.database import get_db

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/users", tags=["users"])


# ========================================================================
# API KEY MANAGEMENT
# ========================================================================

def _hash_api_key(api_key: str, salt: str) -> str:
    """Hash API key with salt using PBKDF2."""
    return hashlib.pbkdf2_hmac(
        'sha256',
        api_key.encode(),
        bytes.fromhex(salt),
        100000,
    ).hex()


def _generate_api_key() -> str:
    """Generate cryptographically secure API key."""
    return os.urandom(32).hex()


def _generate_salt() -> str:
    """Generate random salt."""
    return os.urandom(32).hex()


@router.post("/me/api-keys", response_model=APIKeyResponse)
async def create_api_key(
    request: APIKeyCreateRequest,
    authorization: str = Header(...),
    db: Session = Depends(get_db)
):
    """Create new API key for user.
    
    Args:
        request: API key creation request
        authorization: Bearer token
        db: Database session
        
    Returns:
        API key response (note: actual key only returned once)
    """
    token = authorization.replace("Bearer ", "")
    payload = verify_jwt_token(token)
    if not payload:
        raise HTTPException(status_code=401, detail="Invalid token")
    
    user_id = payload.get("sub")
    user = db.query(User).filter(User.user_id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    # Generate key
    api_key = _generate_api_key()
    salt = _generate_salt()
    key_hash = _hash_api_key(api_key, salt)
    
    # Create key object
    key_obj = APIKey(
        key_id=uuid.uuid4(),
        user_id=user_id,
        key_hash=key_hash,
        key_salt=salt,
        name=request.name,
        expires_at=request.expires_at,
    )
    
    db.add(key_obj)
    
    # Audit log
    audit = AuditLog(
        user_id=user_id,
        action_type=AuditActionType.API_KEY_CREATED,
        resource_id=str(key_obj.key_id),
        resource_type="api_key",
        result="SUCCESS",
        details={"name": request.name, "expires_at": request.expires_at.isoformat() if request.expires_at else None},
    )
    db.add(audit)
    db.commit()
    
    logger.info(f"API key created for user {user_id}: {request.name}")
    
    return APIKeyResponse(
        key_id=str(key_obj.key_id),
        name=request.name,
        created_at=key_obj.created_at,
        expires_at=key_obj.expires_at,
        api_key=api_key,  # Return actual key only once (not stored in DB)
    )


@router.get("/me/api-keys", response_model=APIKeyListResponse)
async def list_api_keys(
    authorization: str = Header(...),
    db: Session = Depends(get_db)
):
    """List all API keys for user.
    
    Args:
        authorization: Bearer token
        db: Database session
        
    Returns:
        List of API keys (hashes only, no secrets)
    """
    token = authorization.replace("Bearer ", "")
    payload = verify_jwt_token(token)
    if not payload:
        raise HTTPException(status_code=401, detail="Invalid token")
    
    user_id = payload.get("sub")
    keys = db.query(APIKey).filter(
        APIKey.user_id == user_id,
        APIKey.is_revoked == False,
    ).all()
    
    return APIKeyListResponse(
        keys=[
            {
                "key_id": str(k.key_id),
                "name": k.name,
                "created_at": k.created_at,
                "last_used_at": k.last_used_at,
                "expires_at": k.expires_at,
            }
            for k in keys
        ]
    )


@router.post("/me/api-keys/{key_id}/revoke")
async def revoke_api_key(
    key_id: str,
    authorization: str = Header(...),
    db: Session = Depends(get_db)
):
    """Revoke API key.
    
    Args:
        key_id: Key ID to revoke
        authorization: Bearer token
        db: Database session
    """
    token = authorization.replace("Bearer ", "")
    payload = verify_jwt_token(token)
    if not payload:
        raise HTTPException(status_code=401, detail="Invalid token")
    
    user_id = payload.get("sub")
    key = db.query(APIKey).filter(
        APIKey.key_id == key_id,
        APIKey.user_id == user_id,
    ).first()
    
    if not key:
        raise HTTPException(status_code=404, detail="API key not found")
    
    if key.is_revoked:
        raise HTTPException(status_code=400, detail="API key already revoked")
    
    key.is_revoked = True
    key.revoked_at = datetime.utcnow()
    
    # Audit log
    audit = AuditLog(
        user_id=user_id,
        action_type=AuditActionType.API_KEY_REVOKED,
        resource_id=str(key.key_id),
        resource_type="api_key",
        result="SUCCESS",
        details={"name": key.name},
    )
    db.add(audit)
    db.commit()
    
    logger.info(f"API key revoked for user {user_id}: {key_id}")
    return {"message": "API key revoked successfully"}


# ========================================================================
# KYC MANAGEMENT
# ========================================================================

@router.post("/me/kyc/submit", response_model=KYCStatusResponse)
async def submit_kyc(
    request: KYCSubmitRequest,
    authorization: str = Header(...),
    db: Session = Depends(get_db)
):
    """Submit KYC documents for verification.
    
    Args:
        request: KYC submission
        authorization: Bearer token
        db: Database session
        
    Returns:
        KYC status
    """
    token = authorization.replace("Bearer ", "")
    payload = verify_jwt_token(token)
    if not payload:
        raise HTTPException(status_code=401, detail="Invalid token")
    
    user_id = payload.get("sub")
    user = db.query(User).filter(User.user_id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    # Update KYC status
    user.kyc_status = KYCStatus.IN_REVIEW
    user.kyc_provider_reference = request.provider_reference
    
    # Audit log
    audit = AuditLog(
        user_id=user_id,
        action_type=AuditActionType.KYC_SUBMITTED,
        resource_id=str(user_id),
        resource_type="kyc",
        result="SUCCESS",
        details={"provider": request.kyc_provider, "reference": request.provider_reference},
    )
    db.add(audit)
    db.commit()
    
    logger.info(f"KYC submitted for user {user_id} via {request.kyc_provider}")
    
    return KYCStatusResponse(
        kyc_status=user.kyc_status,
        kyc_provider_reference=user.kyc_provider_reference,
        kyc_submitted_at=user.updated_at,
    )


@router.get("/me/kyc/status", response_model=KYCStatusResponse)
async def get_kyc_status(
    authorization: str = Header(...),
    db: Session = Depends(get_db)
):
    """Get KYC status for user.
    
    Args:
        authorization: Bearer token
        db: Database session
        
    Returns:
        KYC status
    """
    token = authorization.replace("Bearer ", "")
    payload = verify_jwt_token(token)
    if not payload:
        raise HTTPException(status_code=401, detail="Invalid token")
    
    user_id = payload.get("sub")
    user = db.query(User).filter(User.user_id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    return KYCStatusResponse(
        kyc_status=user.kyc_status,
        kyc_provider_reference=user.kyc_provider_reference,
        kyc_approved_at=user.kyc_approved_at,
    )


@router.post("/admin/kyc/{user_id}/approve")
async def approve_kyc(
    user_id: str,
    authorization: str = Header(...),
    db: Session = Depends(get_db)
):
    """Approve KYC for user (admin only).
    
    Args:
        user_id: User ID to approve
        authorization: Bearer token
        db: Database session
    """
    token = authorization.replace("Bearer ", "")
    payload = verify_jwt_token(token)
    if not payload:
        raise HTTPException(status_code=401, detail="Invalid token")
    
    admin_id = payload.get("sub")
    admin = db.query(User).filter(User.user_id == admin_id).first()
    if not admin or admin.role != UserRole.ADMIN:
        raise HTTPException(status_code=403, detail="Admin access required")
    
    user = db.query(User).filter(User.user_id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    user.kyc_status = KYCStatus.APPROVED
    user.kyc_approved_at = datetime.utcnow()
    
    # Audit log
    audit = AuditLog(
        user_id=user_id,
        action_type=AuditActionType.KYC_VERIFIED,
        resource_id=user_id,
        resource_type="kyc",
        result="SUCCESS",
        details={"approved_by": str(admin_id)},
    )
    db.add(audit)
    db.commit()
    
    logger.info(f"KYC approved for user {user_id} by admin {admin_id}")
    return {"message": "KYC approved"}


@router.post("/admin/kyc/{user_id}/reject")
async def reject_kyc(
    user_id: str,
    reason: str,
    authorization: str = Header(...),
    db: Session = Depends(get_db)
):
    """Reject KYC for user (admin only).
    
    Args:
        user_id: User ID to reject
        reason: Rejection reason
        authorization: Bearer token
        db: Database session
    """
    token = authorization.replace("Bearer ", "")
    payload = verify_jwt_token(token)
    if not payload:
        raise HTTPException(status_code=401, detail="Invalid token")
    
    admin_id = payload.get("sub")
    admin = db.query(User).filter(User.user_id == admin_id).first()
    if not admin or admin.role != UserRole.ADMIN:
        raise HTTPException(status_code=403, detail="Admin access required")
    
    user = db.query(User).filter(User.user_id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    user.kyc_status = KYCStatus.REJECTED
    
    # Audit log
    audit = AuditLog(
        user_id=user_id,
        action_type=AuditActionType.KYC_REJECTED,
        resource_id=user_id,
        resource_type="kyc",
        result="SUCCESS",
        details={"reason": reason, "rejected_by": str(admin_id)},
    )
    db.add(audit)
    db.commit()
    
    logger.info(f"KYC rejected for user {user_id} by admin {admin_id}: {reason}")
    return {"message": "KYC rejected"}


# ========================================================================
# AUDIT LOG RETRIEVAL
# ========================================================================

@router.get("/me/audit-logs", response_model=AuditLogListResponse)
async def get_user_audit_logs(
    skip: int = 0,
    limit: int = 100,
    action_type: Optional[str] = None,
    authorization: str = Header(...),
    db: Session = Depends(get_db)
):
    """Get audit logs for current user.
    
    Args:
        skip: Skip first N logs
        limit: Max logs to return
        action_type: Filter by action type
        authorization: Bearer token
        db: Database session
        
    Returns:
        List of audit logs
    """
    token = authorization.replace("Bearer ", "")
    payload = verify_jwt_token(token)
    if not payload:
        raise HTTPException(status_code=401, detail="Invalid token")
    
    user_id = payload.get("sub")
    
    query = db.query(AuditLog).filter(AuditLog.user_id == user_id)
    
    if action_type:
        query = query.filter(AuditLog.action_type == action_type)
    
    total = query.count()
    logs = query.order_by(AuditLog.timestamp.desc()).offset(skip).limit(limit).all()
    
    return AuditLogListResponse(
        logs=[
            AuditLogResponse(
                log_id=str(log.log_id),
                action_type=log.action_type,
                resource_type=log.resource_type,
                result=log.result,
                timestamp=log.timestamp,
                details=log.details,
            )
            for log in logs
        ],
        total=total,
    )


@router.get("/admin/audit-logs", response_model=AuditLogListResponse)
async def get_all_audit_logs(
    skip: int = 0,
    limit: int = 100,
    user_id: Optional[str] = None,
    action_type: Optional[str] = None,
    authorization: str = Header(...),
    db: Session = Depends(get_db)
):
    """Get all audit logs (admin only).
    
    Args:
        skip: Skip first N logs
        limit: Max logs to return
        user_id: Filter by user
        action_type: Filter by action type
        authorization: Bearer token
        db: Database session
        
    Returns:
        List of audit logs
    """
    token = authorization.replace("Bearer ", "")
    payload = verify_jwt_token(token)
    if not payload:
        raise HTTPException(status_code=401, detail="Invalid token")
    
    admin_id = payload.get("sub")
    admin = db.query(User).filter(User.user_id == admin_id).first()
    if not admin or admin.role != UserRole.ADMIN:
        raise HTTPException(status_code=403, detail="Admin access required")
    
    query = db.query(AuditLog)
    
    if user_id:
        query = query.filter(AuditLog.user_id == user_id)
    
    if action_type:
        query = query.filter(AuditLog.action_type == action_type)
    
    total = query.count()
    logs = query.order_by(AuditLog.timestamp.desc()).offset(skip).limit(limit).all()
    
    return AuditLogListResponse(
        logs=[
            AuditLogResponse(
                log_id=str(log.log_id),
                user_id=str(log.user_id),
                action_type=log.action_type,
                resource_type=log.resource_type,
                result=log.result,
                timestamp=log.timestamp,
                details=log.details,
            )
            for log in logs
        ],
        total=total,
    )
