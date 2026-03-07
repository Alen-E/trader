"""Feature Service Routes."""

import logging
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from datetime import datetime, timedelta

from app.database import get_db
from app.models import Feature, FeatureValue, FeatureImportance

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/features", tags=["features"])


@router.get("")
async def list_features(
    category: str = None,
    is_active: int = 1,
    skip: int = 0,
    limit: int = 100,
    db: Session = Depends(get_db)
):
    """List all features."""
    query = db.query(Feature).filter(Feature.is_active == is_active)
    
    if category:
        query = query.filter(Feature.category == category)
    
    features = query.offset(skip).limit(limit).all()
    
    return {
        "count": len(features),
        "features": [
            {
                "id": f.id,
                "name": f.name,
                "category": f.category,
                "type": f.feature_type,
                "version": f.version
            }
            for f in features
        ]
    }


@router.post("")
async def create_feature(
    name: str,
    category: str,
    feature_type: str,
    data_source: str,
    calculation_config: dict,
    description: str = None,
    parameters: dict = None,
    db: Session = Depends(get_db)
):
    """Create a new feature."""
    feature_id = f"feat_{name.lower().replace(' ', '_')}_{int(datetime.utcnow().timestamp())}"
    
    try:
        feature = Feature(
            id=feature_id,
            name=name,
            category=category,
            feature_type=feature_type,
            data_source=data_source,
            calculation_config=calculation_config,
            description=description,
            parameters=parameters
        )
        db.add(feature)
        db.commit()
        db.refresh(feature)
        
        return {
            "id": feature.id,
            "message": "Feature created successfully"
        }
    except Exception as e:
        db.rollback()
        logger.error(f"Error creating feature: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/{feature_id}")
async def get_feature(
    feature_id: str,
    db: Session = Depends(get_db)
):
    """Get feature details."""
    feature = db.query(Feature).filter(Feature.id == feature_id).first()
    
    if not feature:
        raise HTTPException(status_code=404, detail="Feature not found")
    
    return {
        "id": feature.id,
        "name": feature.name,
        "category": feature.category,
        "type": feature.feature_type,
        "description": feature.description,
        "data_source": feature.data_source,
        "version": feature.version,
        "is_active": feature.is_active
    }


@router.get("/{feature_id}/values/{symbol}")
async def get_feature_values(
    feature_id: str,
    symbol: str,
    days: int = 30,
    db: Session = Depends(get_db)
):
    """Get feature values for a symbol."""
    since = datetime.utcnow() - timedelta(days=days)
    
    values = db.query(FeatureValue).filter(
        FeatureValue.feature_id == feature_id,
        FeatureValue.symbol == symbol,
        FeatureValue.timestamp >= since
    ).order_by(FeatureValue.timestamp).all()
    
    return {
        "feature_id": feature_id,
        "symbol": symbol,
        "period_days": days,
        "count": len(values),
        "values": [
            {
                "timestamp": v.timestamp,
                "value": v.value,
                "is_valid": v.is_valid
            }
            for v in values
        ]
    }


@router.post("/{feature_id}/values")
async def record_feature_value(
    feature_id: str,
    symbol: str,
    value: float,
    timestamp: datetime = None,
    is_valid: int = 1,
    db: Session = Depends(get_db)
):
    """Record a feature value."""
    if timestamp is None:
        timestamp = datetime.utcnow()
    
    try:
        fv = FeatureValue(
            feature_id=feature_id,
            symbol=symbol,
            timestamp=timestamp,
            value=value,
            is_valid=is_valid
        )
        db.add(fv)
        db.commit()
        
        return {
            "message": "Feature value recorded",
            "feature_id": feature_id,
            "symbol": symbol,
            "timestamp": timestamp
        }
    except Exception as e:
        db.rollback()
        logger.error(f"Error recording feature value: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/{feature_id}/importance/{model_id}")
async def get_feature_importance(
    feature_id: str,
    model_id: str,
    db: Session = Depends(get_db)
):
    """Get feature importance score for a model."""
    importance = db.query(FeatureImportance).filter(
        FeatureImportance.feature_id == feature_id,
        FeatureImportance.model_id == model_id
    ).first()
    
    if not importance:
        raise HTTPException(status_code=404, detail="Feature importance not found")
    
    return {
        "feature_id": feature_id,
        "model_id": model_id,
        "importance_score": importance.importance_score,
        "rank": importance.rank,
        "shap_value": importance.shap_value
    }


@router.post("/{feature_id}/importance")
async def record_feature_importance(
    feature_id: str,
    model_id: str,
    importance_score: float,
    rank: int,
    shap_value: float = None,
    db: Session = Depends(get_db)
):
    """Record feature importance score."""
    try:
        importance = FeatureImportance(
            model_id=model_id,
            feature_id=feature_id,
            importance_score=importance_score,
            rank=rank,
            shap_value=shap_value
        )
        db.add(importance)
        db.commit()
        
        return {
            "message": "Feature importance recorded",
            "feature_id": feature_id,
            "model_id": model_id
        }
    except Exception as e:
        db.rollback()
        logger.error(f"Error recording feature importance: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/health")
async def health():
    """Health check."""
    return {
        "status": "healthy",
        "service": "feature_service"
    }
