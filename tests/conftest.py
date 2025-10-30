"""Test configuration and fixtures for pytest"""

import pytest
import tempfile
import os
from typing import Generator
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from unittest.mock import patch, MagicMock
from fastapi.testclient import TestClient

from src.config import settings
from src.database import Base, get_db
from src.main import app
from src.exceptions import QueryBotException


@pytest.fixture(scope="session")
def test_db_url():
    """Create a temporary database for testing"""
    # Create a temporary SQLite database file
    db_fd, db_path = tempfile.mkstemp(suffix=".db")
    os.close(db_fd)
    db_url = f"sqlite:///{db_path}"
    
    yield db_url
    
    # Cleanup
    os.unlink(db_path)


@pytest.fixture(scope="session")
def test_engine(test_db_url):
    """Create test database engine"""
    engine = create_engine(
        test_db_url, 
        connect_args={"check_same_thread": False}
    )
    Base.metadata.create_all(bind=engine)
    yield engine
    Base.metadata.drop_all(bind=engine)


@pytest.fixture
def test_session_factory(test_engine):
    """Create test session factory"""
    return sessionmaker(autocommit=False, autoflush=False, bind=test_engine)


@pytest.fixture
def test_db(test_session_factory):
    """Create test database session"""
    session = test_session_factory()
    try:
        yield session
    finally:
        session.rollback()
        session.close()


@pytest.fixture
def test_client(test_db):
    """Create test client with isolated database"""
    def override_get_db():
        try:
            yield test_db
        finally:
            pass
    
    app.dependency_overrides[get_db] = override_get_db
    client = TestClient(app)
    yield client
    app.dependency_overrides.clear()


@pytest.fixture
def mock_settings():
    """Mock settings for testing"""
    with patch('src.config.settings') as mock:
        mock.secret_key = "test-secret-key"
        mock.database_url = "sqlite:///./test.db"
        mock.ai_provider = "openai"
        mock.openai_api_key = "test-openai-key"
        mock.cors_origins = ["http://localhost:3000"]
        mock.debug = True
        yield mock


@pytest.fixture
def mock_agent():
    """Mock QueryAgent for testing"""
    agent = MagicMock()
    agent.process_natural_language_query.return_value = {
        "natural_language_query": "test query",
        "generated_sql": "SELECT * FROM test",
        "result": "[{'id': 1, 'name': 'test'}]"
    }
    agent.process_natural_language_query_async = MagicMock()
    agent.process_natural_language_query_async.return_value = {
        "natural_language_query": "test query",
        "generated_sql": "SELECT * FROM test",
        "result": "[{'id': 1, 'name': 'test'}]"
    }
    return agent


@pytest.fixture
def mock_analytics():
    """Mock AnalyticsEngine for testing"""
    analytics = MagicMock()
    analytics.perform_analysis.return_value = {
        "data_shape": [2, 2],
        "columns": ["id", "name"],
        "statistics": {"id": {"mean": 1.0, "max": 1.0, "min": 1.0}}
    }
    return analytics


@pytest.fixture
def auth_headers():
    """Create authorization headers for testing"""
    return {"Authorization": "Bearer test-secret-key"}


@pytest.fixture
def sample_query_data():
    """Sample query data for testing"""
    return {
        "natural_language_query": "Show me all users"
    }


@pytest.fixture
def sample_analytics_data():
    """Sample analytics request data"""
    return {
        "query_id": 1,
        "analysis_type": "basic"
    }


# Custom pytest assertions
def assert_error_response(response, expected_status_code, expected_error_code=None):
    """Assert that response contains expected error structure"""
    assert response.status_code == expected_status_code
    data = response.json()
    assert "error" in data
    assert "error_code" in data
    if expected_error_code:
        assert data["error_code"] == expected_error_code


def assert_success_response(response, expected_keys=None):
    """Assert that response contains success structure"""
    assert response.status_code == 200
    data = response.json()
    if expected_keys:
        for key in expected_keys:
            assert key in data
    return data


# Exception testing helpers
def raise_test_exception(exc_type: type, message: str = "Test error"):
    """Helper to raise test exceptions"""
    if exc_type == QueryBotException:
        raise exc_type(message=message)
    else:
        raise exc_type(message)


# Test data generators
def generate_test_queries(count: int = 5):
    """Generate test query data"""
    return [
        {
            "natural_language_query": f"test query {i}",
            "generated_sql": f"SELECT * FROM test_{i}",
            "result": f"[{{'id': {i}, 'data': 'test_{i}'}}]"
        }
        for i in range(count)
    ]