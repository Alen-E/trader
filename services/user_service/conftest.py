"""User Service Tests."""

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
    assert response.json()["service"] == "user_service"


def test_register_user():
    """Test user registration."""
    response = client.post(
        "/register",
        json={
            "email": "test@example.com",
            "password": "SecurePassword123"
        }
    )
    assert response.status_code == 201
    data = response.json()
    assert data["email"] == "test@example.com"
    assert data["status"] == "PENDING_KYC"
    assert data["role"] == "USER"


def test_register_duplicate_user():
    """Test registering duplicate user."""
    # First registration
    client.post(
        "/register",
        json={
            "email": "test@example.com",
            "password": "SecurePassword123"
        }
    )
    
    # Second registration with same email
    response = client.post(
        "/register",
        json={
            "email": "test@example.com",
            "password": "SecurePassword123"
        }
    )
    assert response.status_code == 409


def test_login_user():
    """Test user login."""
    # Register first
    client.post(
        "/register",
        json={
            "email": "test@example.com",
            "password": "SecurePassword123"
        }
    )
    
    # Login
    response = client.post(
        "/login",
        json={
            "email": "test@example.com",
            "password": "SecurePassword123"
        }
    )
    assert response.status_code == 200
    data = response.json()
    assert "access_token" in data
    assert "refresh_token" in data


def test_login_invalid_password():
    """Test login with invalid password."""
    # Register first
    client.post(
        "/register",
        json={
            "email": "test@example.com",
            "password": "SecurePassword123"
        }
    )
    
    # Login with wrong password
    response = client.post(
        "/login",
        json={
            "email": "test@example.com",
            "password": "WrongPassword"
        }
    )
    assert response.status_code == 401


def test_get_profile():
    """Test get user profile."""
    # Register and login
    client.post(
        "/register",
        json={
            "email": "test@example.com",
            "password": "SecurePassword123"
        }
    )
    
    login_response = client.post(
        "/login",
        json={
            "email": "test@example.com",
            "password": "SecurePassword123"
        }
    )
    
    token = login_response.json()["access_token"]
    
    # Get profile
    response = client.get(
        "/me",
        headers={"Authorization": f"Bearer {token}"}
    )
    assert response.status_code == 200
    data = response.json()
    assert data["email"] == "test@example.com"


def test_list_users_admin():
    """Test list users endpoint (admin only)."""
    # Register as user
    client.post(
        "/register",
        json={
            "email": "user@example.com",
            "password": "SecurePassword123"
        }
    )
    
    # Try to list without admin token
    response = client.get(
        "/admin/users",
        headers={"Authorization": "Bearer invalid_token"}
    )
    # Should fail due to invalid token
    assert response.status_code in [401, 422]
