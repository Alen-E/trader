"""Drift Detection Monitor - tracks live vs backtest performance."""

import logging
import asyncio
from typing import Dict, List, Optional, Tuple
from datetime import datetime, timedelta, timezone
from dataclasses import dataclass, field
from collections import deque
import numpy as np

logger = logging.getLogger(__name__)


@dataclass
class MetricSnapshot:
    """Snapshot of metrics at a point in time."""
    timestamp: datetime
    metric_name: str
    value: float
    source: str  # backtest, live_rolling, expected


@dataclass
class DriftAlert:
    """Alert for detected drift."""
    alert_id: str
    model_id: str
    strategy_name: str
    timestamp: datetime
    drift_score: float
    drift_type: str  # performance, feature_distribution, prediction_distribution
    severity: str  # low, medium, high, critical
    deviations: Dict[str, float]  # metric -> deviation
    recommended_action: str  # alert_admin, disable_strategy, rollback_model
    alert_sent: bool = False


@dataclass
class RollingMetrics:
    """Rolling window of metrics for monitoring."""
    metric_name: str
    window_size: int
    values: deque = field(default_factory=deque)
    timestamps: deque = field(default_factory=deque)
    
    def add(self, value: float, timestamp: Optional[datetime] = None):
        """Add value to rolling window."""
        if timestamp is None:
            timestamp = datetime.now(timezone.utc)
        
        self.values.append(value)
        self.timestamps.append(timestamp)
        
        # Maintain window size
        while len(self.values) > self.window_size:
            self.values.popleft()
            self.timestamps.popleft()
    
    def get_moving_average(self) -> Optional[float]:
        """Get moving average."""
        if not self.values:
            return None
        return float(np.mean(list(self.values)))
    
    def get_moving_std(self) -> Optional[float]:
        """Get moving standard deviation."""
        if not self.values or len(self.values) < 2:
            return None
        return float(np.std(list(self.values)))
    
    def get_trend(self) -> Optional[str]:
        """Detect trend: up, down, stable."""
        if len(self.values) < 3:
            return None
        
        recent = list(self.values)[-3:]
        if recent[-1] > recent[0] * 1.05:
            return "up"
        elif recent[-1] < recent[0] * 0.95:
            return "down"
        else:
            return "stable"


class DriftDetector:
    """Monitor and detect model performance drift."""
    
    def __init__(self):
        """Initialize detector."""
        self.model_monitors: Dict[str, 'ModelMonitor'] = {}
        self.drift_alerts: List[DriftAlert] = []
        self.alert_thresholds = {
            "sharpe_ratio": 0.3,      # Expected deviation
            "max_drawdown": 0.08,     # Expected deviation
            "win_rate": 0.15,         # Expected deviation
            "total_return": 0.12      # Expected deviation
        }
        logger.info("DriftDetector initialized")
    
    async def start_monitoring(
        self,
        model_id: str,
        strategy_name: str,
        backtest_metrics: Dict,
        deployment_time: datetime
    ) -> bool:
        """Start monitoring a deployed model.
        
        Args:
            model_id: Model ID
            strategy_name: Strategy name
            backtest_metrics: Expected metrics from backtesting
            deployment_time: When model was deployed
            
        Returns:
            True if monitoring started
        """
        try:
            if model_id in self.model_monitors:
                logger.warning(f"Already monitoring model {model_id}")
                return False
            
            monitor = ModelMonitor(
                model_id=model_id,
                strategy_name=strategy_name,
                backtest_metrics=backtest_metrics,
                deployment_time=deployment_time
            )
            
            self.model_monitors[model_id] = monitor
            logger.info(f"Started monitoring model {model_id}")
            return True
        
        except Exception as e:
            logger.error(f"Error starting monitoring: {e}")
            return False
    
    async def stop_monitoring(self, model_id: str) -> bool:
        """Stop monitoring a model.
        
        Args:
            model_id: Model ID
            
        Returns:
            True if stopped
        """
        try:
            if model_id in self.model_monitors:
                del self.model_monitors[model_id]
                logger.info(f"Stopped monitoring model {model_id}")
                return True
            return False
        
        except Exception as e:
            logger.error(f"Error stopping monitoring: {e}")
            return False
    
    async def record_live_metrics(
        self,
        model_id: str,
        metrics: Dict
    ) -> Tuple[bool, Optional[DriftAlert]]:
        """Record live metrics for a model.
        
        Args:
            model_id: Model ID
            metrics: Live metrics dict
            
        Returns:
            (drift_detected, alert_if_detected)
        """
        try:
            if model_id not in self.model_monitors:
                logger.warning(f"Model {model_id} not being monitored")
                return False, None
            
            monitor = self.model_monitors[model_id]
            
            # Record metrics
            await monitor.record_metrics(metrics)
            
            # Check for drift
            drift_detected, drift_score = await monitor.check_drift(
                self.alert_thresholds
            )
            
            if drift_detected:
                alert = await self._create_drift_alert(
                    model_id,
                    monitor,
                    drift_score,
                    metrics
                )
                
                self.drift_alerts.append(alert)
                
                # Send notification
                await self._send_drift_alert(alert)
                
                logger.warning(
                    f"Drift detected in model {model_id}: "
                    f"score={drift_score:.3f}"
                )
                
                return True, alert
            
            return False, None
        
        except Exception as e:
            logger.error(f"Error recording metrics: {e}")
            return False, None
    
    async def _create_drift_alert(
        self,
        model_id: str,
        monitor: 'ModelMonitor',
        drift_score: float,
        live_metrics: Dict
    ) -> DriftAlert:
        """Create a drift alert.
        
        Args:
            model_id: Model ID
            monitor: ModelMonitor instance
            drift_score: Drift score 0-1
            live_metrics: Live metrics
            
        Returns:
            DriftAlert
        """
        from uuid import uuid4
        
        # Determine severity
        if drift_score > 0.5:
            severity = "critical"
        elif drift_score > 0.35:
            severity = "high"
        elif drift_score > 0.20:
            severity = "medium"
        else:
            severity = "low"
        
        # Calculate deviations
        deviations = {}
        for metric, backtest_val in monitor.backtest_metrics.items():
            if metric in live_metrics:
                live_val = live_metrics[metric]
                if backtest_val != 0:
                    deviation = (live_val - backtest_val) / abs(backtest_val)
                else:
                    deviation = 0
                deviations[metric] = deviation
        
        # Determine recommended action
        if severity == "critical":
            recommended_action = "disable_strategy"
        elif severity == "high":
            recommended_action = "rollback_model"
        else:
            recommended_action = "alert_admin"
        
        alert = DriftAlert(
            alert_id=str(uuid4()),
            model_id=model_id,
            strategy_name=monitor.strategy_name,
            timestamp=datetime.now(timezone.utc),
            drift_score=drift_score,
            drift_type="performance",
            severity=severity,
            deviations=deviations,
            recommended_action=recommended_action
        )
        
        return alert
    
    async def _send_drift_alert(self, alert: DriftAlert):
        """Send drift alert notification.
        
        Args:
            alert: DriftAlert instance
        """
        try:
            import sys
            from pathlib import Path
            notification_service_path = str(Path(__file__).parent.parent.parent.parent.parent / "notification_service")
            if notification_service_path not in sys.path:
                sys.path.insert(0, notification_service_path)
            
            from notification_client import NotificationClient
            client = NotificationClient(base_url="http://localhost:8015")
            
            message = (
                f"DRIFT ALERT [{alert.severity.upper()}]: "
                f"Model {alert.model_id} ({alert.strategy_name}) "
                f"drift_score={alert.drift_score:.3f}\n"
                f"Action: {alert.recommended_action}"
            )
            
            await client.send_security_alert(
                user_id="system",
                email="admin@platform.local",
                alert_type="drift_alert",
                description=message
            )
            
            alert.alert_sent = True
            
        except Exception as e:
            logger.error(f"Error sending drift alert: {e}")
    
    async def get_drift_alerts(
        self,
        model_id: Optional[str] = None,
        strategy_name: Optional[str] = None,
        hours: int = 24
    ) -> List[DriftAlert]:
        """Get drift alerts.
        
        Args:
            model_id: Filter by model ID
            strategy_name: Filter by strategy name
            hours: Only alerts from last N hours
            
        Returns:
            List of DriftAlert
        """
        cutoff = datetime.now(timezone.utc) - timedelta(hours=hours)
        
        alerts = [a for a in self.drift_alerts if a.timestamp >= cutoff]
        
        if model_id:
            alerts = [a for a in alerts if a.model_id == model_id]
        
        if strategy_name:
            alerts = [a for a in alerts if a.strategy_name == strategy_name]
        
        return alerts
    
    async def get_model_status(self, model_id: str) -> Optional[Dict]:
        """Get monitoring status for a model.
        
        Args:
            model_id: Model ID
            
        Returns:
            Status dict or None
        """
        if model_id not in self.model_monitors:
            return None
        
        monitor = self.model_monitors[model_id]
        
        return {
            "model_id": model_id,
            "strategy_name": monitor.strategy_name,
            "deployment_time": monitor.deployment_time.isoformat(),
            "metrics_recorded": len(monitor.live_metrics),
            "current_drift_score": monitor.latest_drift_score,
            "recent_alerts": len([a for a in self.drift_alerts 
                                 if a.model_id == model_id and
                                 a.timestamp > datetime.now(timezone.utc) - timedelta(hours=1)]),
            "monitoring_since": monitor.deployment_time.isoformat()
        }


class ModelMonitor:
    """Monitor for individual model."""
    
    def __init__(
        self,
        model_id: str,
        strategy_name: str,
        backtest_metrics: Dict,
        deployment_time: datetime
    ):
        """Initialize monitor."""
        self.model_id = model_id
        self.strategy_name = strategy_name
        self.backtest_metrics = backtest_metrics
        self.deployment_time = deployment_time
        
        self.live_metrics: Dict[str, Dict] = {}  # timestamp -> metrics
        self.rolling_metrics: Dict[str, RollingMetrics] = {}
        
        # Initialize rolling windows for key metrics
        for metric in ["sharpe_ratio", "max_drawdown", "win_rate", "total_return"]:
            self.rolling_metrics[metric] = RollingMetrics(
                metric_name=metric,
                window_size=30  # 30-period rolling window
            )
        
        self.latest_drift_score = 0.0
    
    async def record_metrics(self, metrics: Dict):
        """Record live metrics snapshot.
        
        Args:
            metrics: Metrics dict
        """
        timestamp = datetime.now(timezone.utc)
        self.live_metrics[timestamp] = metrics
        
        # Update rolling metrics
        for metric in self.rolling_metrics:
            if metric in metrics:
                self.rolling_metrics[metric].add(metrics[metric], timestamp)
    
    async def check_drift(
        self,
        thresholds: Dict[str, float]
    ) -> Tuple[bool, float]:
        """Check if drift detected.
        
        Args:
            thresholds: Maximum deviation thresholds per metric
            
        Returns:
            (drift_detected, drift_score)
        """
        if not self.live_metrics:
            return False, 0.0
        
        # Get latest metrics
        latest_metrics = list(self.live_metrics.values())[-1]
        
        # Calculate deviations
        total_deviation = 0.0
        num_metrics = 0
        
        for metric, threshold in thresholds.items():
            if metric in latest_metrics and metric in self.backtest_metrics:
                backtest_val = self.backtest_metrics[metric]
                live_val = latest_metrics[metric]
                
                if backtest_val != 0:
                    deviation = abs(live_val - backtest_val) / abs(backtest_val)
                else:
                    deviation = abs(live_val)
                
                # Normalize to 0-1
                normalized_deviation = min(deviation / threshold, 1.0)
                total_deviation += normalized_deviation
                num_metrics += 1
        
        # Calculate drift score
        drift_score = total_deviation / num_metrics if num_metrics > 0 else 0.0
        self.latest_drift_score = drift_score
        
        # Detect drift if score > 0.2
        drift_detected = drift_score > 0.2
        
        return drift_detected, drift_score
