import pytest
from unittest.mock import Mock, patch
from src.agent import QueryAgent

class TestQueryAgent:
    @pytest.fixture
    def agent(self):
        return QueryAgent()

    def test_execute_query_success(self, agent):
        with patch.object(agent.db, 'run', return_value="Mock result"):
            result = agent.execute_query("SELECT * FROM test")
            assert result == "Mock result"

    def test_execute_query_error(self, agent):
        with patch.object(agent.db, 'run', side_effect=Exception("DB Error")):
            result = agent.execute_query("SELECT * FROM test")
            assert "Error executing query" in result

    def test_process_natural_language_query(self, agent):
        with patch.object(agent.llm, 'predict', return_value="SELECT * FROM users"), \
             patch.object(agent.db, 'run', return_value="Mock data"), \
             patch.object(agent.db, 'get_table_info', return_value="Table info"):
            result = agent.process_natural_language_query("Show all users")
            assert "natural_language_query" in result
            assert "generated_sql" in result
            assert "result" in result