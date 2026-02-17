"""Wallet Service Tests."""

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.main import app
from app.database import get_db, Base


# Use in-memory SQLite for testing
SQLALCHEMY_DATABASE_URL = "sqlite:///./test.db"

engine = create_engine(
    SQLALCHEMY_DATABASE_URL,
    connect_args={"check_same_thread": False},
)
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base.metadata.create_all(bind=engine)


def override_get_db():
    """Override get_db for testing."""
    try:
        db = TestingSessionLocal()
        yield db
    finally:
        db.close()


app.dependency_overrides[get_db] = override_get_db

client = TestClient(app)


@pytest.fixture(autouse=True)
def cleanup_db():
    """Cleanup database before each test."""
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    yield


def test_health_check():
    """Test health check endpoint."""
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "healthy"
    assert response.json()["service"] == "wallet_service"


def test_create_wallet():
    """Test wallet creation."""
    user_id = "test_user_123"
    response = client.post(
        "/wallets/create",
        json={
            "user_id": user_id,
            "asset": "BTC"
        }
    )
    assert response.status_code == 200
    data = response.json()
    assert data["user_id"] == user_id
    assert data["asset"] == "BTC"
    assert data["balance"] == 0.0


def test_list_wallets():
    """Test list user wallets."""
    user_id = "test_user_123"
    
    # Create wallet
    client.post(
        "/wallets/create",
        json={
            "user_id": user_id,
            "asset": "BTC"
        }
    )
    
    # List wallets
    response = client.get(
        "/wallets",
        params={"user_id": user_id},
        headers={"Authorization": "Bearer token"}
    )
    assert response.status_code == 200
    data = response.json()
    assert len(data) == 1
    assert data[0]["asset"] == "BTC"


def test_get_wallet():
    """Test get wallet details."""
    user_id = "test_user_123"
    
    # Create wallet
    create_response = client.post(
        "/wallets/create",
        json={
            "user_id": user_id,
            "asset": "BTC"
        }
    )
    wallet_id = create_response.json()["wallet_id"]
    
    # Get wallet
    response = client.get(
        f"/wallets/{wallet_id}",
        headers={"Authorization": "Bearer token"}
    )
    assert response.status_code == 200
    data = response.json()
    assert data["wallet_id"] == wallet_id


def test_withdrawal_insufficient_balance():
    """Test withdrawal with insufficient balance."""
    user_id = "test_user_123"
    
    # Create wallet
    create_response = client.post(
        "/wallets/create",
        json={
            "user_id": user_id,
            "asset": "BTC"
        }
    )
    wallet_id = create_response.json()["wallet_id"]
    
    # Try withdrawal
    response = client.post(
        f"/wallets/{wallet_id}/withdraw",
        json={
            "user_id": user_id,
            "to_address": "1A1z7agoat6Rt8CTvP5QYq4qr4KoyJJ78u",
            "amount": 1.0
        }
    )
    assert response.status_code == 400
    assert "Insufficient" in response.json()["detail"]


def test_wallet_history():
    """Test get wallet history."""
    user_id = "test_user_123"
    
    # Create wallet
    create_response = client.post(
        "/wallets/create",
        json={
            "user_id": user_id,
            "asset": "BTC"
        }
    )
    wallet_id = create_response.json()["wallet_id"]
    
    # Get history
    response = client.post(
        f"/wallets/{wallet_id}/history",
        params={"skip": 0, "limit": 100},
        headers={"Authorization": "Bearer token"}
    )
    assert response.status_code == 200
    data = response.json()
    assert "wallet" in data
    assert "ledger_entries" in data
    assert "deposits" in data
    assert "withdrawals" in data


def test_daily_reconciliation():
    """Test daily reconciliation."""
    response = client.post(
        "/wallets/admin/reconcile",
        headers={"Authorization": "Bearer admin_token"}
    )
    assert response.status_code == 200
    data = response.json()
    assert "status" in data
    assert data["status"] in ["reconciled", "mismatch"]
