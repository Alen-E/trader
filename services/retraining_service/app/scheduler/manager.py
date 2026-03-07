"""Retraining Scheduler Manager - orchestrates model retraining cycles."""

import logging
import asyncio
from typing import Dict, List, Optional
from datetime import datetime, timedelta, timezone
from dataclasses import dataclass
from enum import Enum
import json

logger = logging.getLogger(__name__)


class RetrainingFrequency(str, Enum):
    """Retraining schedule frequency."""
    DAILY = "daily"
    WEEKLY = "weekly"
    MONTHLY = "monthly"
    ON_DEMAND = "on_demand"


class RetrainingStatus(str, Enum):
    """Status of a retraining job."""
    SCHEDULED = "scheduled"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    SUPERSEDED = "superseded"


@dataclass
class RetrainingJob:
    """Retraining job configuration and status."""
    job_id: str
    strategy_name: str
    frequency: RetrainingFrequency
    
    # Timing
    created_at: datetime
    last_run: Optional[datetime] = None
    next_run: Optional[datetime] = None
    
    # Execution
    status: RetrainingStatus = RetrainingStatus.SCHEDULED
    running: bool = False
    
    # Results
    new_model_id: Optional[str] = None
    new_model_quality: float = 0.0
    previous_model_id: Optional[str] = None
    improvement: float = 0.0  # Percentage improvement
    
    # Configuration
    improvement_threshold: float = 0.05  # 5% improvement required
    training_data_months: int = 6  # Use 6 months of data
    validation_split: float = 0.2
    
    # Metadata
    enabled: bool = True
    error_message: Optional[str] = None


class RetrainingScheduler:
    """Orchestrates automated model retraining."""
    
    def __init__(self):
        """Initialize scheduler."""
        self.jobs: Dict[str, RetrainingJob] = {}
        self.job_history: List[Dict] = []
        self.running = False
        self.scheduler_task: Optional[asyncio.Task] = None
        logger.info("RetrainingScheduler initialized")
    
    async def start(self):
        """Start the scheduler."""
        if self.running:
            logger.warning("Scheduler already running")
            return
        
        self.running = True
        self.scheduler_task = asyncio.create_task(self._scheduler_loop())
        logger.info("Retraining scheduler started")
    
    async def shutdown(self):
        """Shutdown the scheduler."""
        self.running = False
        if self.scheduler_task:
            self.scheduler_task.cancel()
            try:
                await self.scheduler_task
            except asyncio.CancelledError:
                pass
        logger.info("Retraining scheduler shutdown")
    
    async def add_job(
        self,
        strategy_name: str,
        frequency: RetrainingFrequency,
        improvement_threshold: float = 0.05,
        training_data_months: int = 6
    ) -> str:
        """Add a retraining job.
        
        Args:
            strategy_name: Strategy to retrain
            frequency: How often to retrain
            improvement_threshold: Minimum improvement % to deploy
            training_data_months: Months of data to use for training
            
        Returns:
            Job ID
        """
        from uuid import uuid4
        
        job_id = str(uuid4())
        
        # Calculate next run time
        next_run = self._calculate_next_run(frequency)
        
        job = RetrainingJob(
            job_id=job_id,
            strategy_name=strategy_name,
            frequency=frequency,
            created_at=datetime.now(timezone.utc),
            next_run=next_run,
            improvement_threshold=improvement_threshold,
            training_data_months=training_data_months
        )
        
        self.jobs[job_id] = job
        
        logger.info(
            f"Added retraining job for {strategy_name} "
            f"(frequency: {frequency.value})"
        )
        
        return job_id
    
    async def remove_job(self, job_id: str) -> bool:
        """Remove a retraining job.
        
        Args:
            job_id: Job ID
            
        Returns:
            True if removed
        """
        if job_id in self.jobs:
            del self.jobs[job_id]
            logger.info(f"Removed retraining job {job_id}")
            return True
        return False
    
    async def trigger_immediate_retraining(
        self,
        strategy_name: str,
        reason: str = ""
    ) -> str:
        """Trigger immediate retraining for a strategy.
        
        Args:
            strategy_name: Strategy name
            reason: Reason for immediate retraining
            
        Returns:
            Job ID
        """
        from uuid import uuid4
        
        job_id = str(uuid4())
        
        job = RetrainingJob(
            job_id=job_id,
            strategy_name=strategy_name,
            frequency=RetrainingFrequency.ON_DEMAND,
            created_at=datetime.now(timezone.utc),
            next_run=datetime.now(timezone.utc)
        )
        
        self.jobs[job_id] = job
        
        logger.info(f"Triggered immediate retraining for {strategy_name}: {reason}")
        
        return job_id
    
    async def _scheduler_loop(self):
        """Main scheduler loop."""
        while self.running:
            try:
                now = datetime.now(timezone.utc)
                
                # Check for jobs that need to run
                for job_id, job in list(self.jobs.items()):
                    if not job.enabled:
                        continue
                    
                    if job.next_run and now >= job.next_run and not job.running:
                        # Start job
                        await self._execute_job(job)
                
                # Check every 60 seconds
                await asyncio.sleep(60)
            
            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error(f"Error in scheduler loop: {e}")
                await asyncio.sleep(60)
    
    async def _execute_job(self, job: RetrainingJob):
        """Execute a retraining job.
        
        Args:
            job: RetrainingJob to execute
        """
        job.running = True
        job.status = RetrainingStatus.RUNNING
        
        start_time = datetime.now(timezone.utc)
        
        try:
            logger.info(f"Starting retraining job for {job.strategy_name}")
            
            # Get training data
            training_data = await self._prepare_training_data(
                job.strategy_name,
                job.training_data_months
            )
            
            if not training_data:
                raise Exception("Failed to prepare training data")
            
            # Get current deployed model
            current_model = await self._get_current_model(job.strategy_name)
            job.previous_model_id = current_model
            
            # Train new model
            new_model = await self._train_model(
                job.strategy_name,
                training_data,
                job.training_data_months
            )
            
            if not new_model:
                raise Exception("Failed to train new model")
            
            job.new_model_id = new_model["model_id"]
            job.new_model_quality = new_model["quality_score"]
            
            # Compare with current model
            improvement = await self._compare_models(
                job.strategy_name,
                job.previous_model_id,
                job.new_model_id
            )
            
            job.improvement = improvement
            
            # Deploy if improvement threshold met
            if improvement >= job.improvement_threshold:
                deploy_success = await self._deploy_model(job.new_model_id)
                
                if deploy_success:
                    job.status = RetrainingStatus.COMPLETED
                    logger.info(
                        f"Retraining completed: {job.strategy_name} "
                        f"improvement={improvement:.2%}"
                    )
                else:
                    raise Exception("Failed to deploy model")
            else:
                job.status = RetrainingStatus.COMPLETED
                logger.info(
                    f"Retraining completed but model not deployed: "
                    f"improvement={improvement:.2%} "
                    f"(threshold={job.improvement_threshold:.2%})"
                )
            
        except Exception as e:
            job.status = RetrainingStatus.FAILED
            job.error_message = str(e)
            logger.error(f"Retraining job failed: {e}")
        
        finally:
            job.running = False
            job.last_run = start_time
            
            # Schedule next run
            job.next_run = self._calculate_next_run(
                job.frequency,
                job.last_run
            )
            
            # Log job completion
            self.job_history.append({
                "job_id": job.job_id,
                "strategy_name": job.strategy_name,
                "status": job.status.value,
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "improvement": job.improvement,
                "new_model_id": job.new_model_id,
                "error": job.error_message
            })
    
    async def _prepare_training_data(
        self,
        strategy_name: str,
        months: int
    ) -> Optional[Dict]:
        """Prepare training data.
        
        Args:
            strategy_name: Strategy name
            months: Number of months of data
            
        Returns:
            Training data dict or None
        """
        try:
            # Call data service to fetch historical data
            from datetime import datetime, timedelta
            
            end_date = datetime.now(timezone.utc)
            start_date = end_date - timedelta(days=30*months)
            
            # In production, fetch from data service
            logger.info(f"Prepared training data for {strategy_name}")
            
            return {
                "start_date": start_date,
                "end_date": end_date,
                "data_points": 1000  # placeholder
            }
        
        except Exception as e:
            logger.error(f"Error preparing training data: {e}")
            return None
    
    async def _get_current_model(self, strategy_name: str) -> Optional[str]:
        """Get currently deployed model for strategy.
        
        Args:
            strategy_name: Strategy name
            
        Returns:
            Model ID or None
        """
        try:
            # Call model registry service
            logger.info(f"Retrieved current model for {strategy_name}")
            return "current_model_id"  # placeholder
        
        except Exception as e:
            logger.error(f"Error getting current model: {e}")
            return None
    
    async def _train_model(
        self,
        strategy_name: str,
        training_data: Dict,
        months: int
    ) -> Optional[Dict]:
        """Train a new model.
        
        Args:
            strategy_name: Strategy name
            training_data: Training data dict
            months: Training data months
            
        Returns:
            Model dict or None
        """
        try:
            # Call training service
            logger.info(f"Trained new model for {strategy_name}")
            
            return {
                "model_id": "new_model_id",
                "quality_score": 0.85,
                "training_metrics": {},
                "backtest_metrics": {}
            }
        
        except Exception as e:
            logger.error(f"Error training model: {e}")
            return None
    
    async def _compare_models(
        self,
        strategy_name: str,
        model_a_id: Optional[str],
        model_b_id: str
    ) -> float:
        """Compare models and calculate improvement.
        
        Args:
            strategy_name: Strategy name
            model_a_id: Current model ID
            model_b_id: New model ID
            
        Returns:
            Improvement percentage
        """
        try:
            # Call model registry service for comparison
            logger.info(f"Compared models for {strategy_name}")
            return 0.08  # placeholder - 8% improvement
        
        except Exception as e:
            logger.error(f"Error comparing models: {e}")
            return 0.0
    
    async def _deploy_model(self, model_id: str) -> bool:
        """Deploy a model.
        
        Args:
            model_id: Model ID
            
        Returns:
            True if deployed successfully
        """
        try:
            # Call model registry service to deploy
            logger.info(f"Deployed model {model_id}")
            return True
        
        except Exception as e:
            logger.error(f"Error deploying model: {e}")
            return False
    
    def _calculate_next_run(
        self,
        frequency: RetrainingFrequency,
        last_run: Optional[datetime] = None
    ) -> datetime:
        """Calculate next run time.
        
        Args:
            frequency: Retraining frequency
            last_run: Last run time
            
        Returns:
            Next run datetime
        """
        now = datetime.now(timezone.utc)
        
        if last_run is None:
            # First run
            if frequency == RetrainingFrequency.DAILY:
                return now + timedelta(days=1)
            elif frequency == RetrainingFrequency.WEEKLY:
                return now + timedelta(days=7)
            elif frequency == RetrainingFrequency.MONTHLY:
                return now + timedelta(days=30)
            else:
                return now
        else:
            # Subsequent runs
            if frequency == RetrainingFrequency.DAILY:
                return last_run + timedelta(days=1)
            elif frequency == RetrainingFrequency.WEEKLY:
                return last_run + timedelta(days=7)
            elif frequency == RetrainingFrequency.MONTHLY:
                return last_run + timedelta(days=30)
            else:
                return last_run
    
    async def get_job_status(self, job_id: str) -> Optional[Dict]:
        """Get job status.
        
        Args:
            job_id: Job ID
            
        Returns:
            Job status dict or None
        """
        if job_id not in self.jobs:
            return None
        
        job = self.jobs[job_id]
        
        return {
            "job_id": job_id,
            "strategy_name": job.strategy_name,
            "frequency": job.frequency.value,
            "status": job.status.value,
            "running": job.running,
            "last_run": job.last_run.isoformat() if job.last_run else None,
            "next_run": job.next_run.isoformat() if job.next_run else None,
            "improvement": job.improvement,
            "new_model_id": job.new_model_id,
            "error": job.error_message
        }
    
    async def get_all_jobs(self) -> List[Dict]:
        """Get all job statuses."""
        return [await self.get_job_status(job_id) for job_id in self.jobs.keys()]
