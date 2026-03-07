"""Pytest configuration for user service tests."""

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
import uuid
from datetime import datetime

from app.database import get_db
from app.models import Base, User, UserRole, UserStatus, KYCStatus
from app.main import app


# Use in-memory SQLite for tests
TEST_SQLALCHEMY_DATABASE_URL = "sqlite:///:memory:"

@pytest.fixture(scope="function")
def test_db():
    """Create test database."""
    engine = create_engine(
        TEST_SQLALCHEMY_DATABASE_URL,
        connect_args={"check_same_thread": False}
    )
    Base.metadata.create_all(bind=engine)
    TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    
    def override_get_db():
        db = TestingSessionLocal()
        try:
            yield db
        finally:
            db.close()
    
    app.dependency_overrides[get_db] = override_get_db
    
    yield TestingSessionLocal
    
    app.dependency_overrides.clear()


@pytest.fixture
def client(test_db):
    """Create test client."""
    from fastapi.testclient import TestClient
    return TestClient(app)


@pytest.fixture
def test_user_data():
    """Test user data."""
    return {
        "email": "test@example.com",
        "password": "secure_password_123"
    }


@pytest.fixture
def test_user(test_db, test_user_data):
    """Create test user."""
    from app.auth import hash_password
    
    db = test_db()
    user = User(
        user_id=uuid.uuid4(),
        email=test_user_data["email"],
        password_hash=hash_password(test_user_data["password"]),
        role=UserRole.TRADER,
        status=UserStatus.ACTIVE,
        kyc_status=KYCStatus.APPROVED,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


@pytest.fixture
def auth_token(client, test_user_data):
    """Get auth token for test user."""
    # Register user
    response = client.post(
        "/users/register",
        json=test_user_data
    )
    assert response.status_code in [200, 201]
    
    # Login
    response = client.post(
        "/users/login",
        json=test_user_data
    )
    assert response.status_code == 200
    return response.json()["access_token"]
