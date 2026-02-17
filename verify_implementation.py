"""
Verification Script for dataset_schema_1.md Implementation.
Tests all required components and module structure.
"""

import sys
import inspect
from datetime import datetime
from uuid import uuid4


def test_module_structure():
    """Verify correct module structure."""
    print("\n" + "="*60)
    print("1. MODULE STRUCTURE VERIFICATION")
    print("="*60)
    
    try:
        from services.ai_dataset import schema
        
        # Check all required modules exist
        required_modules = [
            'base', 'market_features', 'position_features', 
            'risk_features', 'execution_features', 'reward_schema',
            'labels', 'dataset_row', 'version'
        ]
        
        for module_name in required_modules:
            module = __import__(f'services.ai_dataset.schema.{module_name}', fromlist=[module_name])
            print(f"✓ {module_name}.py")
        
        return True
    except Exception as e:
        print(f"✗ Module structure error: {e}")
        return False


def test_eventstore_interface():
    """Verify EventStore interface implementation."""
    print("\n" + "="*60)
    print("2. EVENTSTORE INTERFACE VERIFICATION")
    print("="*60)
    
    try:
        from services.ai_dataset.schema import (
            EventStore, DomainEvent, EventType, EventQuery,
            EventStoreException, EventStoreConnectionError,
            EventStorePersistenceError, DB_CONFIG
        )
        
        # Check abstract methods
        abstract_methods = [
            'append_event', 'append_events', 'get_events',
            'get_events_for_aggregate', 'replay_events',
            'health_check', 'close'
        ]
        
        for method in abstract_methods:
            if hasattr(EventStore, method):
                print(f"✓ {method}()")
            else:
                print(f"✗ {method}() missing")
                return False
        
        # Check event types
        print(f"\n✓ Event types defined: {len(EventType)} types")
        
        # Check database config
        required_config = ['host', 'port', 'user', 'password', 'database']
        for key in required_config:
            if key in DB_CONFIG:
                print(f"✓ DB_CONFIG['{key}']")
        
        return True
    except Exception as e:
        print(f"✗ EventStore error: {e}")
        return False


def test_feature_schemas():
    """Verify all feature schema classes."""
    print("\n" + "="*60)
    print("3. FEATURE SCHEMA VERIFICATION")
    print("="*60)
    
    try:
        from services.ai_dataset.schema import (
            MarketFeatures, Position, PortfolioState,
            ValueAtRisk, RiskSnapshot, Order, Execution,
            RewardSignal, Label, DatasetRow
        )
        
        schemas = {
            'MarketFeatures': MarketFeatures,
            'Position': Position,
            'PortfolioState': PortfolioState,
            'ValueAtRisk': ValueAtRisk,
            'RiskSnapshot': RiskSnapshot,
            'Order': Order,
            'Execution': Execution,
            'RewardSignal': RewardSignal,
            'Label': Label,
            'DatasetRow': DatasetRow,
        }
        
        for name, schema_class in schemas.items():
            # Check dataclass
            if hasattr(schema_class, '__dataclass_fields__'):
                fields = len(schema_class.__dataclass_fields__)
                print(f"✓ {name} ({fields} fields)")
            else:
                print(f"✗ {name} not a dataclass")
                return False
            
            # Check to_dict method
            if hasattr(schema_class, 'to_dict'):
                print(f"  ✓ to_dict() method")
        
        return True
    except Exception as e:
        print(f"✗ Feature schema error: {e}")
        return False


def test_versioning_system():
    """Verify schema versioning."""
    print("\n" + "="*60)
    print("4. SCHEMA VERSIONING VERIFICATION")
    print("="*60)
    
    try:
        from services.ai_dataset.schema import (
            SchemaVersion, VersionManager, SCHEMA_METADATA
        )
        
        # Check versions
        versions = list(SchemaVersion)
        print(f"✓ {len(versions)} schema versions defined")
        for version in versions:
            print(f"  ✓ {version.value}")
        
        # Check VersionManager
        print(f"\n✓ VersionManager.CURRENT_VERSION = {VersionManager.CURRENT_VERSION.value}")
        print(f"✓ {len(SCHEMA_METADATA)} schema metadata entries")
        
        return True
    except Exception as e:
        print(f"✗ Versioning error: {e}")
        return False


def test_dataset_row():
    """Verify DatasetRow functionality."""
    print("\n" + "="*60)
    print("5. DATASET ROW VERIFICATION")
    print("="*60)
    
    try:
        from services.ai_dataset.schema import (
            DatasetRow, MarketFeatures, PortfolioState,
            Position, PositionSide
        )
        
        # Create test position
        position = Position(
            symbol="AAPL",
            quantity=100,
            entry_price=150.0,
            current_price=155.0,
            side=PositionSide.LONG
        )
        print(f"✓ Created Position: {position.symbol} x {position.quantity}")
        
        # Create test portfolio
        portfolio = PortfolioState(
            total_notional_value=100000,
            total_cash=50000,
            total_equity=150000,
            positions=[position]
        )
        print(f"✓ Created PortfolioState with {len(portfolio.positions)} positions")
        
        # Create test dataset row
        row = DatasetRow(
            row_id="row_001",
            timestamp=datetime.utcnow(),
            symbol="AAPL",
            position_state=portfolio
        )
        print(f"✓ Created DatasetRow: {row.row_id}")
        
        # Test to_dict
        row_dict = row.to_dict()
        print(f"✓ Serialized DatasetRow to dict ({len(row_dict)} keys)")
        
        # Test feature vector
        features = row.to_feature_vector()
        print(f"✓ Generated feature vector ({len(features)} features)")
        
        return True
    except Exception as e:
        print(f"✗ DatasetRow error: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_serialization():
    """Verify serialization to dict and JSON."""
    print("\n" + "="*60)
    print("6. SERIALIZATION VERIFICATION")
    print("="*60)
    
    try:
        from services.ai_dataset.schema import (
            DomainEvent, EventType, Order, OrderSide,
            OrderType, ExecutionMetrics, Execution
        )
        
        # Test event serialization
        event = DomainEvent(
            event_id=uuid4(),
            event_type=EventType.MARKET_DATA,
            aggregate_id="AAPL",
            timestamp=datetime.utcnow(),
            data={"price": 150.5, "volume": 1000000}
        )
        event_dict = event.to_dict()
        print(f"✓ DomainEvent to_dict(): {len(event_dict)} fields")
        
        event_json = event.to_json()
        print(f"✓ DomainEvent to_json(): {len(event_json)} chars")
        
        # Test order serialization
        order = Order(
            order_id="ORD-001",
            symbol="AAPL",
            side=OrderSide.BUY,
            order_type=OrderType.LIMIT,
            quantity=100,
            price=150.0
        )
        order_dict = order.to_dict()
        print(f"✓ Order to_dict(): {len(order_dict)} fields")
        
        return True
    except Exception as e:
        print(f"✗ Serialization error: {e}")
        return False


def test_database_config():
    """Verify PostgreSQL configuration."""
    print("\n" + "="*60)
    print("7. DATABASE CONFIGURATION VERIFICATION")
    print("="*60)
    
    try:
        from services.ai_dataset.schema import DB_CONFIG
        
        config_items = {
            'host': 'localhost',
            'port': 5432,
            'user': 'postgres',
            'password': 'TELnet@123#',
            'database': 'czarTrade',
        }
        
        all_correct = True
        for key, expected_value in config_items.items():
            actual_value = DB_CONFIG.get(key)
            if actual_value == expected_value:
                print(f"✓ DB_CONFIG['{key}'] = {actual_value}")
            else:
                print(f"✗ DB_CONFIG['{key}'] = {actual_value} (expected {expected_value})")
                all_correct = False
        
        return all_correct
    except Exception as e:
        print(f"✗ Database config error: {e}")
        return False


def test_enums():
    """Verify enum definitions."""
    print("\n" + "="*60)
    print("8. ENUM DEFINITIONS VERIFICATION")
    print("="*60)
    
    try:
        from services.ai_dataset.schema import (
            EventType, PositionSide, OrderSide, OrderType,
            OrderStatus, LabelType, RewardType
        )
        
        enums = {
            'EventType': EventType,
            'PositionSide': PositionSide,
            'OrderSide': OrderSide,
            'OrderType': OrderType,
            'OrderStatus': OrderStatus,
            'LabelType': LabelType,
            'RewardType': RewardType,
        }
        
        for name, enum_class in enums.items():
            value_count = len(enum_class)
            print(f"✓ {name}: {value_count} values")
        
        return True
    except Exception as e:
        print(f"✗ Enum error: {e}")
        return False


def main():
    """Run all verification tests."""
    print("\n")
    print("╔" + "="*58 + "╗")
    print("║" + " "*20 + "IMPLEMENTATION VERIFICATION" + " "*10 + "║")
    print("║" + " "*20 + "dataset_schema_1.md" + " "*18 + "║")
    print("╚" + "="*58 + "╝")
    
    tests = [
        ("Module Structure", test_module_structure),
        ("EventStore Interface", test_eventstore_interface),
        ("Feature Schemas", test_feature_schemas),
        ("Versioning System", test_versioning_system),
        ("Dataset Row", test_dataset_row),
        ("Serialization", test_serialization),
        ("Database Config", test_database_config),
        ("Enums", test_enums),
    ]
    
    results = {}
    for test_name, test_func in tests:
        results[test_name] = test_func()
    
    # Summary
    print("\n" + "="*60)
    print("SUMMARY")
    print("="*60)
    
    passed = sum(1 for v in results.values() if v)
    total = len(results)
    
    for test_name, result in results.items():
        status = "✓ PASS" if result else "✗ FAIL"
        print(f"{status}: {test_name}")
    
    print("\n" + "="*60)
    print(f"TOTAL: {passed}/{total} tests passed")
    print("="*60 + "\n")
    
    return all(results.values())


if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
