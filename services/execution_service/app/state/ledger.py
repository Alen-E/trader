"""Trade ledger management."""

from dataclasses import dataclass, field
from typing import Dict, List
from datetime import datetime

from app.core.enums import OrderSide, OrderStatus


@dataclass
class LedgerEntry:
    """Immutable trade ledger entry."""

    order_id: str
    client_order_id: str
    symbol: str
    side: OrderSide
    quantity: float
    price: float
    fees: float
    pnl: float = 0.0
    status: OrderStatus = OrderStatus.RECORDED
    timestamp: datetime = field(default_factory=datetime.utcnow)

    def to_dict(self) -> Dict:
        """Convert to dict."""
        return {
            "order_id": self.order_id,
            "client_order_id": self.client_order_id,
            "symbol": self.symbol,
            "side": self.side.value,
            "quantity": self.quantity,
            "price": self.price,
            "fees": self.fees,
            "pnl": self.pnl,
            "status": self.status.value,
            "timestamp": self.timestamp.isoformat(),
        }


class TradeLedger:
    """Append-only trade ledger."""

    def __init__(self):
        """Initialize ledger."""
        self._entries: List[LedgerEntry] = []

    def record(self, entry: LedgerEntry) -> None:
        """Record trade entry (append-only).

        Args:
            entry: LedgerEntry to append
        """
        self._entries.append(entry)

    def get_by_order_id(self, order_id: str) -> List[LedgerEntry]:
        """Get entries by order ID.

        Args:
            order_id: Order ID

        Returns:
            List of matching entries
        """
        return [e for e in self._entries if e.order_id == order_id]

    def get_by_client_order_id(self, client_order_id: str) -> List[LedgerEntry]:
        """Get entries by client order ID.

        Args:
            client_order_id: Client order ID

        Returns:
            List of matching entries
        """
        return [e for e in self._entries if e.client_order_id == client_order_id]

    def get_by_symbol(self, symbol: str) -> List[LedgerEntry]:
        """Get entries by symbol.

        Args:
            symbol: Trading symbol

        Returns:
            List of matching entries
        """
        return [e for e in self._entries if e.symbol == symbol]

    def get_all(self) -> List[LedgerEntry]:
        """Get all entries.

        Returns:
            List of all entries
        """
        return list(self._entries)

    def get_stats(self) -> Dict:
        """Get ledger statistics.

        Returns:
            Statistics dict
        """
        if not self._entries:
            return {
                "total_trades": 0,
                "total_buy_qty": 0,
                "total_sell_qty": 0,
                "total_fees": 0,
                "total_pnl": 0,
                "realized_pnl": 0,
            }

        total_buy_qty = sum(
            e.quantity for e in self._entries if e.side == OrderSide.BUY
        )
        total_sell_qty = sum(
            e.quantity for e in self._entries if e.side == OrderSide.SELL
        )
        total_fees = sum(e.fees for e in self._entries)
        total_pnl = sum(e.pnl for e in self._entries)
        realized_pnl = total_pnl  # PnL already includes fees

        return {
            "total_trades": len(self._entries),
            "total_buy_qty": total_buy_qty,
            "total_sell_qty": total_sell_qty,
            "total_fees": total_fees,
            "total_pnl": total_pnl,
            "realized_pnl": realized_pnl,
        }

    def to_dict(self) -> Dict:
        """Convert to dict."""
        return {
            "entries": [e.to_dict() for e in self._entries],
            "stats": self.get_stats(),
        }
