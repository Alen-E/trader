"""Portfolio exposure aggregation."""

from dataclasses import dataclass, field
from decimal import Decimal
from typing import Dict

from observability.logging import get_logger


logger = get_logger(__name__)


@dataclass
class ExposureMetrics:
    """Exposure metrics."""

    total_notional: Decimal = Decimal("0")
    long_notional: Decimal = Decimal("0")
    short_notional: Decimal = Decimal("0")
    gross_notional: Decimal = Decimal("0")
    net_notional: Decimal = Decimal("0")
    correlation_exposure: float = 0.0


class ExposureAggregator:
    """Aggregates exposure across portfolio."""

    def __init__(self):
        """Initialize exposure aggregator."""
        self.positions: Dict[str, dict] = {}
        self.metrics = ExposureMetrics()

    def add_position(
        self,
        symbol: str,
        side: str,
        quantity: Decimal,
        entry_price: Decimal,
    ) -> None:
        """Add or update position.

        Args:
            symbol: Trading symbol.
            side: Position side (LONG/SHORT).
            quantity: Position quantity.
            entry_price: Entry price.
        """
        notional = quantity * entry_price
        self.positions[symbol] = {
            "side": side,
            "quantity": quantity,
            "entry_price": entry_price,
            "notional": notional,
        }
        self._recalculate_metrics()

    def close_position(self, symbol: str) -> None:
        """Close position.

        Args:
            symbol: Trading symbol.
        """
        if symbol in self.positions:
            del self.positions[symbol]
            self._recalculate_metrics()

    def _recalculate_metrics(self) -> None:
        """Recalculate aggregated exposure metrics."""
        long_notional = Decimal("0")
        short_notional = Decimal("0")

        for pos in self.positions.values():
            if pos["side"].upper() == "LONG":
                long_notional += pos["notional"]
            else:
                short_notional += pos["notional"]

        self.metrics.long_notional = long_notional
        self.metrics.short_notional = short_notional
        self.metrics.gross_notional = long_notional + short_notional
        self.metrics.net_notional = long_notional - short_notional
        self.metrics.total_notional = self.metrics.gross_notional

    def get_symbol_exposure(self, symbol: str) -> Decimal:
        """Get exposure for a symbol.

        Args:
            symbol: Trading symbol.

        Returns:
            Notional exposure for symbol.
        """
        if symbol in self.positions:
            return self.positions[symbol]["notional"]
        return Decimal("0")

    def get_sector_exposure(self, symbols_by_sector: Dict[str, list]) -> dict:
        """Get exposure by sector.

        Args:
            symbols_by_sector: Map of sector to symbol list.

        Returns:
            Dictionary of sector exposures.
        """
        sector_exposure = {}
        for sector, symbols in symbols_by_sector.items():
            exposure = sum(
                self.get_symbol_exposure(symbol) for symbol in symbols
            )
            sector_exposure[sector] = float(exposure)
        return sector_exposure

    def get_long_short_ratio(self) -> float:
        """Get long/short ratio.

        Returns:
            Ratio of long to short notional.
        """
        if self.metrics.short_notional == 0:
            return float('inf') if self.metrics.long_notional > 0 else 0.0

        return float(self.metrics.long_notional / self.metrics.short_notional)

    def is_over_exposed(self, limit: Decimal) -> bool:
        """Check if gross exposure exceeds limit.

        Args:
            limit: Exposure limit.

        Returns:
            True if over-exposed.
        """
        return self.metrics.gross_notional > limit

    def get_status(self) -> dict:
        """Get exposure status.

        Returns:
            Status dictionary.
        """
        return {
            "total_notional": float(self.metrics.total_notional),
            "long_notional": float(self.metrics.long_notional),
            "short_notional": float(self.metrics.short_notional),
            "gross_notional": float(self.metrics.gross_notional),
            "net_notional": float(self.metrics.net_notional),
            "long_short_ratio": self.get_long_short_ratio(),
            "positions_count": len(self.positions),
            "positions": {
                symbol: {
                    "side": pos["side"],
                    "quantity": float(pos["quantity"]),
                    "entry_price": float(pos["entry_price"]),
                    "notional": float(pos["notional"]),
                }
                for symbol, pos in self.positions.items()
            },
        }
