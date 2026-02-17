"""FastAPI main application for backtest service."""

import logging
import sys
from pathlib import Path
from datetime import datetime
from fastapi import FastAPI, HTTPException
from contextlib import asynccontextmanager
import csv
from decimal import Decimal

from .engine import BacktestEngine
from .config import BacktestConfig
from .schemas import BacktestRequestSchema, BacktestResponseSchema, HealthResponseSchema
from .exceptions import BacktestException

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

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Handle startup and shutdown."""
    logger.info("=" * 80)
    logger.info("Backtest Service Starting")
    logger.info("=" * 80)
    yield
    logger.info("=" * 80)
    logger.info("Backtest Service Stopping")
    logger.info("=" * 80)


app = FastAPI(
    title="Backtest Service",
    description="Phase 5: Walk-forward backtesting with no look-ahead bias",
    version="1.0.0",
    lifespan=lifespan
)


def load_candles(symbol: str, start_index: int, end_index: int) -> list:
    """Load candles from CSV.
    
    Args:
        symbol: Trading symbol.
        start_index: Start index.
        end_index: End index.
        
    Returns:
        List of candle dicts.
    """
    # Try multiple data sources
    paths = [
        f"services/data_service/data/{symbol.lower()}/v1/candles.csv",
        f"services/data_service/data/{symbol}.csv",
        f"data/{symbol}.csv"
    ]
    
    candles = []
    for path in paths:
        try:
            with open(path, 'r') as f:
                reader = csv.DictReader(f)
                for row in reader:
                    candles.append({
                        'open': float(row['open']),
                        'high': float(row['high']),
                        'low': float(row['low']),
                        'close': float(row['close']),
                        'volume': float(row['volume'])
                    })
            
            logger.info(f"Loaded {len(candles)} candles from {path}")
            return candles[start_index:end_index]
        
        except FileNotFoundError:
            continue
        except Exception as e:
            logger.error(f"Error loading from {path}: {e}")
            continue
    
    raise HTTPException(
        status_code=404,
        detail=f"Could not find candle data for {symbol}"
    )


def get_strategy_signal(candle_index: int, candles: list) -> str:
    """Get strategy signal (simple mock).
    
    Args:
        candle_index: Current candle index.
        candles: All candles.
        
    Returns:
        BUY, SELL, or HOLD.
    """
    if candle_index < 5:
        return "HOLD"
    
    # Simple SMA crossover: BUY on crossover up
    sma5 = sum(c['close'] for c in candles[max(0, candle_index-5):candle_index]) / 5
    sma20 = sum(c['close'] for c in candles[max(0, candle_index-20):candle_index]) / max(1, min(20, candle_index))
    
    current_close = candles[candle_index]['close']
    
    if current_close > sma5 > sma20 and candle_index > 25:
        return "BUY"
    elif current_close < sma5 and candle_index > 25:
        return "SELL"
    
    return "HOLD"


@app.get("/health", response_model=HealthResponseSchema)
async def health_check():
    """Health check endpoint."""
    return HealthResponseSchema(
        status="healthy",
        service="backtest-service",
        version="1.0.0"
    )


@app.post("/backtest", response_model=BacktestResponseSchema)
async def run_backtest(request: BacktestRequestSchema) -> BacktestResponseSchema:
    """Run backtest on historical data.
    
    Args:
        request: Backtest request with parameters.
        
    Returns:
        Backtest results with metrics.
    """
    try:
        logger.info(f"Starting backtest: {request.symbol} [{request.start_index}:{request.end_index}]")
        
        # Load candles
        candles = load_candles(request.symbol, request.start_index, request.end_index)
        
        if len(candles) < 2:
            raise HTTPException(
                status_code=400,
                detail=f"Insufficient data: need at least 2 candles, got {len(candles)}"
            )
        
        # Create config
        config = BacktestConfig(
            symbol=request.symbol,
            initial_capital=Decimal(str(request.initial_capital)),
            start_index=request.start_index,
            end_index=min(request.end_index, request.start_index + len(candles))
        )
        
        # Create engine
        engine = BacktestEngine(config)
        
        # Walk-forward loop
        for i, candle in enumerate(candles):
            try:
                # Get strategy signal (only using past data)
                signal = get_strategy_signal(i, candles[:i+1])
                
                # Process candle
                current_price = Decimal(str(candle['close']))
                engine.process_candle(i, candle, signal, current_price)
                
            except Exception as e:
                logger.error(f"Error processing candle {i}: {e}")
                raise
        
        # Get results
        results = engine.get_results()
        
        logger.info(f"Backtest completed: return={results['total_return_pct']:.2f}%, "
                   f"trades={results['total_trades']}, "
                   f"sharpe={results['sharpe_ratio']:.2f}")
        
        # Send notification on successful backtest
        if notification_client:
            try:
                notification_client.send_webhook_notification(
                    user_id="backtest_service",
                    event_type="backtest_completed",
                    message=f"Backtest completed for {request.symbol}: Return {results['total_return_pct']:.2f}%, {results['total_trades']} trades"
                )
            except Exception as e:
                logger.warning(f"Failed to send backtest notification: {e}")
        
        return BacktestResponseSchema(**results)
    
    except BacktestException as e:
        logger.error(f"Backtest error: {e}")
        
        # Send alert on backtest error
        if notification_client:
            try:
                notification_client.send_security_alert(
                    user_id="backtest_service",
                    alert_type="backtest_error",
                    severity="medium",
                    message=f"Backtest error for {request.symbol}: {str(e)}"
                )
            except Exception as notif_err:
                logger.warning(f"Failed to send backtest error notification: {notif_err}")
        
        raise HTTPException(status_code=400, detail=str(e))
    
    except Exception as e:
        logger.error(f"Unexpected error: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail="Internal server error")


@app.get("/")
async def root():
    """Root endpoint."""
    return {
        "service": "Backtest Service",
        "phase": "Phase 5",
        "version": "1.0.0",
        "endpoints": {
            "GET /health": "Health check",
            "POST /backtest": "Run backtest",
            "GET /docs": "API documentation"
        }
    }


if __name__ == "__main__":
    import uvicorn
    # Port 8700 - Backtest Service (as defined in docker-compose.yml)
    uvicorn.run(
        "app.main:app",
        host="0.0.0.0",
        port=8700,
        log_level="info"
    )
