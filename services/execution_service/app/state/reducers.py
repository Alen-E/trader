"""
Phase 8: Pure Reducer Functions.

Each reducer is a pure function: (state, event) -> new_state.
Reducers MUST NOT:
- Mutate input state (state is frozen)
- Log or call external services
- Access clocks or randomness
- Raise on normal operation (only on corruption)

Every reducer increments sequence by exactly 1.
"""

from dataclasses import replace
from typing import Any, Dict, Callable

from app.state.base import TradingState


def reduce_order_placed(state: TradingState, event: Dict[str, Any]) -> TradingState:
    """
    Reduce ORDER_PLACED event.
    
    Args:
        state: Current trading state
        event: Event dict with keys: order_id, symbol, side, quantity, price
        
    Returns:
        TradingState: New state with order added to open_orders.
        
    Raises:
        RuntimeError: If event is malformed or state corruption detected.
    """
    required_keys = {"order_id", "symbol", "side", "quantity", "price"}
    if not required_keys.issubset(event.keys()):
        raise RuntimeError(f"ORDER_PLACED missing required keys: {required_keys}")
    
    order_id = event["order_id"]
    if order_id in state.open_orders:
        raise RuntimeError(f"Order {order_id} already exists")
    
    new_open_orders = dict(state.open_orders)
    new_open_orders[order_id] = {
        "symbol": event["symbol"],
        "side": event["side"],
        "quantity": event["quantity"],
        "price": event["price"],
        "status": "open",
    }
    
    return replace(
        state,
        open_orders=new_open_orders,
        sequence=state.sequence + 1,
    )


def reduce_fill_received(state: TradingState, event: Dict[str, Any]) -> TradingState:
    """
    Reduce FILL_RECEIVED event.
    
    Processes a partial or full fill of an open order.
    Updates position and removes order if fully filled.
    
    Args:
        state: Current trading state
        event: Event dict with keys: order_id, symbol, quantity, price, commission
        
    Returns:
        TradingState: New state with position updated and order removed if fully filled.
        
    Raises:
        RuntimeError: If order not found or fill exceeds open quantity.
    """
    required_keys = {"order_id", "symbol", "quantity", "price", "commission"}
    if not required_keys.issubset(event.keys()):
        raise RuntimeError(f"FILL_RECEIVED missing required keys: {required_keys}")
    
    order_id = event["order_id"]
    if order_id not in state.open_orders:
        raise RuntimeError(f"Order {order_id} not found")
    
    order = state.open_orders[order_id]
    fill_qty = event["quantity"]
    fill_price = event["price"]
    commission = event["commission"]
    
    # Validate fill doesn't exceed order quantity
    if fill_qty > order["quantity"]:
        raise RuntimeError(f"Fill quantity {fill_qty} exceeds order {order['quantity']}")
    
    # Update position
    new_positions = dict(state.positions)
    current_pos = new_positions.get(event["symbol"], 0.0)
    
    # Determine side direction
    side_multiplier = 1.0 if order["side"] == "BUY" else -1.0
    new_pos = current_pos + (fill_qty * side_multiplier)
    new_positions[event["symbol"]] = new_pos
    
    # Update balance (cost)
    new_balances = dict(state.balances)
    cost = fill_qty * fill_price + commission
    current_balance = new_balances.get("USDT", 0.0)
    new_balance = current_balance - cost if order["side"] == "BUY" else current_balance + (fill_qty * fill_price - commission)
    new_balances["USDT"] = new_balance
    
    # Update or remove order
    new_open_orders = dict(state.open_orders)
    remaining_qty = order["quantity"] - fill_qty
    if remaining_qty > 0:
        new_open_orders[order_id] = replace(order, quantity=remaining_qty) if isinstance(order, dict) else order.copy()
        new_open_orders[order_id]["quantity"] = remaining_qty
    else:
        del new_open_orders[order_id]
    
    return replace(
        state,
        positions=new_positions,
        balances=new_balances,
        open_orders=new_open_orders,
        sequence=state.sequence + 1,
    )


def reduce_position_opened(state: TradingState, event: Dict[str, Any]) -> TradingState:
    """
    Reduce POSITION_OPENED event.
    
    Records explicit position opening (e.g., from leverage trading).
    
    Args:
        state: Current trading state
        event: Event dict with keys: symbol, quantity, entry_price
        
    Returns:
        TradingState: New state with position recorded.
        
    Raises:
        RuntimeError: If event is malformed.
    """
    required_keys = {"symbol", "quantity", "entry_price"}
    if not required_keys.issubset(event.keys()):
        raise RuntimeError(f"POSITION_OPENED missing required keys: {required_keys}")
    
    new_positions = dict(state.positions)
    symbol = event["symbol"]
    quantity = event["quantity"]
    
    current_pos = new_positions.get(symbol, 0.0)
    new_positions[symbol] = current_pos + quantity
    
    return replace(
        state,
        positions=new_positions,
        sequence=state.sequence + 1,
    )


def reduce_position_closed(state: TradingState, event: Dict[str, Any]) -> TradingState:
    """
    Reduce POSITION_CLOSED event.
    
    Records position closure and realizes P&L.
    
    Args:
        state: Current trading state
        event: Event dict with keys: symbol, quantity, exit_price, entry_price
        
    Returns:
        TradingState: New state with position closed and P&L realized.
        
    Raises:
        RuntimeError: If position insufficient or event malformed.
    """
    required_keys = {"symbol", "quantity", "exit_price", "entry_price"}
    if not required_keys.issubset(event.keys()):
        raise RuntimeError(f"POSITION_CLOSED missing required keys: {required_keys}")
    
    symbol = event["symbol"]
    close_qty = event["quantity"]
    exit_price = event["exit_price"]
    entry_price = event["entry_price"]
    
    # Check position exists and is sufficient
    current_pos = state.positions.get(symbol, 0.0)
    if abs(current_pos) < close_qty:
        raise RuntimeError(f"Insufficient position {current_pos} to close {close_qty}")
    
    # Calculate P&L
    pnl = close_qty * (exit_price - entry_price)
    
    # Update position
    new_positions = dict(state.positions)
    new_pos = current_pos - close_qty if current_pos > 0 else current_pos + close_qty
    if abs(new_pos) < 1e-8:
        del new_positions[symbol]
    else:
        new_positions[symbol] = new_pos
    
    # Realize P&L
    new_realized_pnl = state.realized_pnl + pnl
    
    return replace(
        state,
        positions=new_positions,
        realized_pnl=new_realized_pnl,
        sequence=state.sequence + 1,
    )


def reduce_balance_updated(state: TradingState, event: Dict[str, Any]) -> TradingState:
    """
    Reduce BALANCE_UPDATED event.
    
    Records balance changes (deposits, withdrawals, fees).
    
    Args:
        state: Current trading state
        event: Event dict with keys: symbol, amount (can be negative)
        
    Returns:
        TradingState: New state with updated balance.
        
    Raises:
        RuntimeError: If event malformed.
    """
    required_keys = {"symbol", "amount"}
    if not required_keys.issubset(event.keys()):
        raise RuntimeError(f"BALANCE_UPDATED missing required keys: {required_keys}")
    
    symbol = event["symbol"]
    amount = event["amount"]
    
    new_balances = dict(state.balances)
    current_balance = new_balances.get(symbol, 0.0)
    new_balance = current_balance + amount
    
    if new_balance < 0:
        raise RuntimeError(f"Balance cannot go negative for {symbol}: {new_balance}")
    
    new_balances[symbol] = new_balance
    
    return replace(
        state,
        balances=new_balances,
        sequence=state.sequence + 1,
    )


def reduce_ledger_entry_created(state: TradingState, event: Dict[str, Any]) -> TradingState:
    """
    Reduce LEDGER_ENTRY_CREATED event.
    
    Records audit trail entries (fees, funding, etc.).
    For now, simply increments sequence.
    
    Args:
        state: Current trading state
        event: Event dict with keys: entry_type, details
        
    Returns:
        TradingState: New state with incremented sequence.
        
    Raises:
        RuntimeError: If event malformed.
    """
    required_keys = {"entry_type", "details"}
    if not required_keys.issubset(event.keys()):
        raise RuntimeError(f"LEDGER_ENTRY_CREATED missing required keys: {required_keys}")
    
    # Ledger entries don't modify trading state, just record in sequence
    return replace(
        state,
        sequence=state.sequence + 1,
    )


# Registry of all reducer functions
REDUCERS: Dict[str, Callable[[TradingState, Dict[str, Any]], TradingState]] = {
    "ORDER_PLACED": reduce_order_placed,
    "FILL_RECEIVED": reduce_fill_received,
    "POSITION_OPENED": reduce_position_opened,
    "POSITION_CLOSED": reduce_position_closed,
    "BALANCE_UPDATED": reduce_balance_updated,
    "LEDGER_ENTRY_CREATED": reduce_ledger_entry_created,
}


def get_reducer(event_type: str) -> Callable[[TradingState, Dict[str, Any]], TradingState]:
    """
    Get reducer for event type.
    
    Args:
        event_type: Type of event (e.g., "ORDER_PLACED")
        
    Returns:
        Callable: Reducer function for this event type.
        
    Raises:
        RuntimeError: If no reducer exists for this event type.
    """
    if event_type not in REDUCERS:
        raise RuntimeError(f"No reducer found for event type: {event_type}")
    
    return REDUCERS[event_type]
