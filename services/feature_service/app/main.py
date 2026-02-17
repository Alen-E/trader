"""
Feature Service API - Production-grade feature engineering microservice.

Endpoints:
- GET /features - Compute features from data service
- GET /health - Service health status
- GET /metrics - Service metrics

Features:
- 40+ crypto-specific indicators
- Production data quality validation
- Comprehensive error handling
- Structured logging
- Feature versioning
"""

import logging
import sys
from pathlib import Path
import pandas as pd
from fastapi import FastAPI, HTTPException
from fastapi.responses import JSONResponse

from .client import fetch_candles
from .engineer import FeatureEngineer
from .config import FeatureConfig
from .schemas import FeaturesResponse, ErrorResponse, HealthStatus, FeatureRow, FeatureMetadata, DataQualityReport
from .metrics import ExecutionTimer, service_metrics

# Add notification service to path
notification_service_path = str(Path(__file__).parent.parent.parent.parent / "notification_service")
if notification_service_path not in sys.path:
    sys.path.insert(0, notification_service_path)

try:
    from notification_client import NotificationClient
    notification_client = NotificationClient(base_url="http://localhost:8015")
except ImportError:
    logging.warning("Notification service not available")
    notification_client = None

# ================== LOGGING SETUP ==================
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)

# ================== APP INITIALIZATION ==================
app = FastAPI(
    title="Feature Service",
    description="Production crypto feature engineering microservice",
    version="2.0"
)

# Initialize config
try:
    config = FeatureConfig()
    logger.info("Feature config initialized: version=%s", config.feature_version)
except ValueError as e:
    logger.error("Invalid feature config: %s", str(e))
    config = FeatureConfig()  # Use defaults


@app.get(
    "/features",
    response_model=FeaturesResponse,
    summary="Generate features",
    description="Fetch candles and compute all indicators"
)
def get_features():
    """
    Compute features from data service.
    
    Returns:
        FeaturesResponse with features and metadata
    
    Raises:
        HTTPException: If data service unavailable or features fail
    """
    with ExecutionTimer("get_features") as timer:
        try:
            # Fetch candles from data service
            logger.info("Fetching candles from data service...")
            candles = fetch_candles()
            
            if not candles:
                raise ValueError("No candles received from data service")
            
            logger.info("Received %d candles", len(candles))
            
            # Convert to DataFrame
            df = pd.DataFrame(candles)
            
            # Compute features
            engineer = FeatureEngineer(config)
            features_df, metadata = engineer.add_features(df)
            
            # Convert to response format
            feature_rows = []
            for _, row in features_df.iterrows():
                row_dict = row.to_dict()
                feature_rows.append(FeatureRow(**row_dict))
            
            # Build quality report if available
            quality_report = None
            if "quality_issues" in metadata:
                quality_report = DataQualityReport(**metadata["quality_issues"])
            
            # Build metadata
            response_metadata = FeatureMetadata(
                feature_version=metadata.get("feature_version", config.feature_version),
                input_rows=metadata.get("input_rows", len(df)),
                output_rows=metadata.get("output_rows", len(features_df)),
                warm_up_dropped=metadata.get("warm_up_dropped", 0),
                feature_count=metadata.get("feature_count", len(features_df.columns)),
                quality_report=quality_report
            )
            
            # Build response
            response = FeaturesResponse(
                metadata=response_metadata,
                features=feature_rows
            )
            
            # Record metrics
            elapsed_ms = timer.get_elapsed_ms()
            service_metrics.record_success(elapsed_ms)
            
            # Send notification on successful feature computation
            if notification_client:
                try:
                    notification_client.send_webhook_notification(
                        user_id="feature_service",
                        event_type="features_computed",
                        message=f"Successfully computed {len(features_df.columns)} features from {len(df)} candles in {elapsed_ms:.1f}ms"
                    )
                except Exception as e:
                    logger.warning(f"Failed to send feature computation notification: {e}")
            
            logger.info(
                "Features computed successfully: rows=%d features=%d time=%.1fms",
                len(features_df),
                len(features_df.columns),
                elapsed_ms
            )
            
            return response
        
        except ValueError as e:
            error_msg = f"Data validation failed: {str(e)}"
            logger.error(error_msg)
            service_metrics.record_failure(error_msg)
            
            # Send alert on validation failure
            if notification_client:
                try:
                    notification_client.send_security_alert(
                        user_id="feature_service",
                        alert_type="feature_validation_error",
                        severity="medium",
                        message=error_msg
                    )
                except Exception as notif_err:
                    logger.warning(f"Failed to send validation error notification: {notif_err}")
            
            raise HTTPException(
                status_code=400,
                detail=error_msg
            )
        
        except RuntimeError as e:
            error_msg = f"Data service error: {str(e)}"
            logger.error(error_msg)
            service_metrics.record_failure(error_msg)
            raise HTTPException(
                status_code=503,
                detail=error_msg
            )
        
        except Exception as e:
            error_msg = f"Feature engineering failed: {str(e)}"
            logger.exception(error_msg)
            service_metrics.record_failure(error_msg)
            raise HTTPException(
                status_code=500,
                detail=error_msg
            )


@app.get(
    "/health",
    response_model=HealthStatus,
    summary="Health check",
    description="Service health status"
)
def health_check():
    """
    Health check endpoint.
    
    Returns:
        HealthStatus with current service status
    """
    try:
        # Quick health check (config is initialized)
        status = "healthy"
        
        # Check if we can reach data service by attempting fetch
        try:
            candles = fetch_candles()
            if not candles:
                status = "degraded"
        except:
            status = "degraded"
        
        logger.debug("Health check: status=%s", status)
        
        return HealthStatus(
            status=status,
            version="2.0"
        )
    
    except Exception as e:
        logger.error("Health check failed: %s", str(e))
        raise HTTPException(
            status_code=500,
            detail="Health check failed"
        )


@app.get(
    "/metrics",
    summary="Service metrics",
    description="Aggregated service metrics"
)
def get_metrics():
    """
    Get service metrics.
    
    Returns:
        Dictionary with service metrics
    """
    metrics_dict = service_metrics.to_dict()
    metrics_dict["version"] = "2.0"
    
    logger.debug("Metrics retrieved: %s", metrics_dict)
    
    return metrics_dict


@app.get(
    "/version",
    summary="Service version",
    description="Feature service version"
)
def get_version():
    """
    Get service version.
    
    Returns:
        Dictionary with version information
    """
    return {
        "service": "feature_service",
        "version": "2.0",
        "feature_schema_version": config.feature_version
    }


@app.exception_handler(ValueError)
async def value_error_handler(request, exc):
    """Handle validation errors."""
    logger.error("Validation error: %s", str(exc))
    return JSONResponse(
        status_code=400,
        content=ErrorResponse(
            error="Validation Error",
            detail=str(exc)
        ).model_dump()
    )


@app.exception_handler(Exception)
async def general_exception_handler(request, exc):
    """Handle all other exceptions."""
    logger.exception("Unhandled exception: %s", str(exc))
    return JSONResponse(
        status_code=500,
        content=ErrorResponse(
            error="Internal Server Error",
            detail=str(exc)
        ).model_dump()
    )


if __name__ == "__main__":
    import uvicorn
    # Port 8500 - Feature Service (as defined in docker-compose.yml)
    uvicorn.run(
        app,
        host="0.0.0.0",
        port=8500,
        log_level="info"
    )
