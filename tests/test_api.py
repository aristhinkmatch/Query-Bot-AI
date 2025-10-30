import pytest
from fastapi.testclient import TestClient
from src.main import app
from unittest.mock import patch
from src.config import settings

client = TestClient(app)

class TestAPI:
    def test_health_check(self):
        response = client.get("/health")
        assert response.status_code == 200
        data = response.json()
        assert "status" in data
        assert "database" in data
        assert "timestamp" in data

    @patch('src.main.get_agent')
    def test_process_query_success(self, mock_get_agent):
        mock_agent = mock_get_agent.return_value
        mock_agent.process_natural_language_query.return_value = {
            "natural_language_query": "test query",
            "generated_sql": "SELECT * FROM test",
            "result": "test result"
        }

        # Mock API key auth
        with patch('src.auth.settings.secret_key', 'test_key'):
            response = client.post(
                "/query",
                json={"natural_language_query": "test query"},
                headers={"Authorization": "Bearer test_key"}
            )
            assert response.status_code == 200
            data = response.json()
            assert "query_id" in data
            assert data["generated_sql"] == "SELECT * FROM test"

    def test_process_query_no_auth(self):
        response = client.post("/query", json={"natural_language_query": "test query"})
        assert response.status_code == 403  # Forbidden due to missing auth

    def test_process_query_invalid_input(self):
        with patch('src.auth.settings.secret_key', 'test_key'):
            response = client.post(
                "/query",
                json={"natural_language_query": "Hi"},  # Too short
                headers={"Authorization": "Bearer test_key"}
            )
            assert response.status_code == 422  # Validation error

    @patch('src.main.get_analytics')
    def test_perform_analytics_success(self, mock_get_analytics):
        mock_analytics = mock_get_analytics.return_value
        mock_analytics.perform_analysis.return_value = {
            "data_shape": [2, 2],
            "statistics": {"test": "data"}
        }

        with patch('src.auth.settings.secret_key', 'test_key'):
            response = client.post(
                "/analytics",
                json={"query_id": 1, "analysis_type": "basic"},
                headers={"Authorization": "Bearer test_key"}
            )
            assert response.status_code == 200
            data = response.json()
            assert "analytics_id" in data
            assert "analysis" in data

    def test_get_queries_paginated(self):
        with patch('src.auth.settings.secret_key', 'test_key'):
            response = client.get(
                "/queries?page=1&per_page=10",
                headers={"Authorization": "Bearer test_key"}
            )
            assert response.status_code == 200
            data = response.json()
            assert "queries" in data
            assert "pagination" in data

    def test_get_stats(self):
        with patch('src.auth.settings.secret_key', 'test_key'):
            response = client.get(
                "/stats",
                headers={"Authorization": "Bearer test_key"}
            )
            assert response.status_code == 200
            data = response.json()
            assert "total_queries" in data
            assert "total_analytics" in data
            assert "recent_queries" in data