import pytest
from datetime import datetime, timedelta
from unittest.mock import Mock, patch, MagicMock
import sys
import os

# Add the project root to the path
project_root = os.path.dirname(os.path.dirname(os.path.dirname(__file__)))
sys.path.insert(0, project_root)

from agents.palm_production_agent import TBSProductionAgent
from models.tbs_production import TBSProduction
from services.tbs_analyzer import TBSAnalyzer
from tools.production_tools import TBSProductionTools

class TestTBSProductionAgent:
    """Test suite for TBS Production Agent"""

    @pytest.fixture
    def agent(self):
        """Create a TBS agent instance for testing"""
        # Mock the tools to avoid database connections
        with patch('agents.palm_production_agent.TBSProductionTools') as mock_tools, \
             patch('agents.palm_production_agent.TBSAnalyzer') as mock_analyzer:

            mock_tools_instance = Mock()
            mock_analyzer_instance = Mock()

            mock_tools.return_value = mock_tools_instance
            mock_analyzer.return_value = mock_analyzer_instance

            agent = TBSProductionAgent()
            agent.tools = mock_tools_instance
            agent.analyzer = mock_analyzer_instance

            yield agent

            agent.close()

    def test_agent_initialization(self, agent):
        """Test agent initializes correctly"""
        assert agent is not None
        assert isinstance(agent.conversation_history, list)
        assert len(agent.conversation_history) == 0

    def test_daily_tbs_calculation(self, agent):
        """Test daily TBS calculation"""
        # Mock the analyzer to return test data
        agent.analyzer.get_daily_tbs.return_value = {
            "date": "2024-01-15",
            "total_tbs": 650000,
            "own_plantations": 450000,
            "third_party": 200000,
            "efficiency": {
                "tbs_efficiency": 0.85,
                "cpo_yield": 0.22,
                "pk_yield": 0.05
            }
        }

        result = agent.get_daily_tbs("2024-01-15")

        assert "date" in result
        assert "total_tbs" in result
        assert "own_plantations" in result
        assert "third_party" in result
        assert result["total_tbs"] == 650000

    def test_daily_tbs_with_yesterday(self, agent):
        """Test getting yesterday's TBS data"""
        # Mock the tools
        agent.tools.get_yesterday_tbs.return_value = {
            "date": "2024-01-14",
            "total_tbs": 640700,
            "own_plantations": 435130,
            "third_party": 5270,
            "efficiency": {
                "tbs_efficiency": 0.82
            }
        }

        result = agent.process_query("tampilkan TBS kemarin")

        assert "query" in result
        assert "response" in result
        assert "kemarin" in result["response"].lower() or "yesterday" in result["response"].lower()

    def test_anomaly_detection(self, agent):
        """Test anomaly detection functionality"""
        # Mock the tools to return test anomalies
        agent.tools.detect_tbs_anomalies.return_value = [
            {
                "date": "2024-01-15",
                "previous_date": "2024-01-14",
                "current_tbs": 450000,
                "previous_tbs": 640700,
                "change_percent": -29.7,
                "type": "drop",
                "severity": "critical"
            },
            {
                "date": "2024-01-10",
                "previous_date": "2024-01-09",
                "current_tbs": 529230,
                "previous_tbs": 626510,
                "change_percent": -15.5,
                "type": "drop",
                "severity": "warning"
            }
        ]

        result = agent.process_query("cek anomali TBS")

        assert "data" in result
        assert "anomalies" in result["data"]
        assert len(result["data"]["anomalies"]) > 0
        assert result["data"]["anomalies"][0]["type"] == "drop"
        assert result["data"]["anomalies"][0]["change_percent"] < 0

    def test_tbs_drop_detection(self, agent):
        """Test detection of TBS drops > 20%"""
        # Mock the tools to return test anomalies with >20% drop
        agent.tools.detect_tbs_anomalies.return_value = [
            {
                "date": "2024-01-15",
                "previous_date": "2024-01-14",
                "current_tbs": 400000,
                "previous_tbs": 600000,
                "change_percent": -33.3,  # > 20% drop
                "type": "drop",
                "severity": "critical"
            }
        ]

        result = agent.process_query("check TBS anomalies")

        assert "data" in result
        assert "anomalies" in result["data"]
        assert len(result["data"]["anomalies"]) > 0
        # Verify the drop is significant
        assert abs(result["data"]["anomalies"][0]["change_percent"]) > 20

    def test_indonesian_query_support(self, agent):
        """Test support for Indonesian queries"""
        # Mock the analyzer
        agent.analyzer.get_daily_tbs.return_value = {
            "date": "2024-01-15",
            "total_tbs": 650000,
            "own_plantations": 450000,
            "third_party": 200000,
            "efficiency": {"tbs_efficiency": 0.85}
        }

        # Test Indonesian query
        result = agent.process_query("tampilkan TBS kemarin")

        assert result["language"] == "Indonesian"
        assert "response" in result
        assert "tanggal" in result["response"] or "TBS" in result["response"]

    def test_english_query_support(self, agent):
        """Test support for English queries"""
        # Mock the analyzer
        agent.analyzer.get_daily_tbs.return_value = {
            "date": "2024-01-15",
            "total_tbs": 650000,
            "own_plantations": 450000,
            "third_party": 200000,
            "efficiency": {"tbs_efficiency": 0.85}
        }

        # Test English query
        result = agent.process_query("show today's TBS")

        assert result["language"] == "English"
        assert "response" in result

    def test_trend_analysis(self, agent):
        """Test trend analysis functionality"""
        # Mock the tools
        agent.tools.get_tbs_trend.return_value = {
            "period": "30 days",
            "average_tbs": 600000,
            "average_efficiency": 0.84,
            "trend": {
                "direction": "increasing",
                "latest_change_percent": 5.2
            },
            "data_points": 30
        }

        result = agent.process_query("show TBS trend 30 days")

        assert "data" in result
        assert "average_tbs" in result["data"]
        assert "trend" in result["data"]
        assert result["data"]["trend"]["direction"] == "increasing"

    def test_source_comparison(self, agent):
        """Test source comparison functionality"""
        # Mock the tools
        agent.tools.compare_tbs_sources.return_value = {
            "total_tbs": 4200000,
            "own_plantations": {
                "amount": 3150000,
                "percentage": 75.0
            },
            "third_party": {
                "amount": 1050000,
                "percentage": 25.0
            },
            "data_points": 7
        }

        result = agent.process_query("compare TBS sources this week")

        assert "data" in result
        assert "own_plantations" in result["data"]
        assert "third_party" in result["data"]
        assert result["data"]["own_plantations"]["percentage"] > result["data"]["third_party"]["percentage"]

    def test_conversation_history(self, agent):
        """Test conversation history tracking"""
        # Mock the analyzer
        agent.analyzer.get_daily_tbs.return_value = {
            "date": "2024-01-15",
            "total_tbs": 650000
        }

        # Make multiple queries
        agent.process_query("show today's TBS")
        agent.process_query("show TBS trend 7 days")

        assert len(agent.conversation_history) == 2
        assert agent.conversation_history[0]["query"] == "show today's TBS"
        assert agent.conversation_history[1]["query"] == "show TBS trend 7 days"

    def test_proactive_insights(self, agent):
        """Test proactive insights generation"""
        # Mock the tools
        agent.tools.detect_tbs_anomalies.return_value = [
            {
                "date": "2024-01-15",
                "severity": "critical",
                "type": "drop"
            }
        ]

        agent.tools.get_week_tbs_summary.return_value = {
            "efficiency": {"tbs_efficiency": 0.75}
        }

        agent.tools.get_yesterday_tbs.return_value = {
            "total_tbs": 0
        }

        insights = agent.get_proactive_insights()

        assert isinstance(insights, list)
        assert len(insights) > 0
        # Should have multiple insight types
        insight_types = [i["type"] for i in insights]
        assert "anomaly" in insight_types or "efficiency" in insight_types or "data_quality" in insight_types

    def test_error_handling(self, agent):
        """Test error handling in query processing"""
        # Mock the analyzer to raise an error
        agent.analyzer.get_daily_tbs.side_effect = Exception("Database error")

        result = agent.process_query("show today's TBS")

        assert "error" in result
        assert "response" in result

    def test_efficiency_calculation(self):
        """Test TBS efficiency calculation"""
        analyzer = TBSAnalyzer()

        # Test normal efficiency
        efficiency = analyzer.calculate_tbs_efficiency(1000, 850)
        assert efficiency == 0.85

        # Test zero division
        efficiency = analyzer.calculate_tbs_efficiency(0, 100)
        assert efficiency == 0.0

        # Test with decimals
        efficiency = analyzer.calculate_tbs_efficiency(1234.56, 987.65)
        assert abs(efficiency - 0.8) < 0.001

    def test_default_response(self, agent):
        """Test default response for unrecognized queries"""
        result = agent.process_query("random unrecognized query")

        assert "response" in result
        assert "data" in result

    def test_query_parsing(self, agent):
        """Test query parsing for different intents"""
        # Test daily query
        query = "show today's TBS"
        intent, params = agent._parse_query(query)
        assert intent == "daily_tbs"

        # Test trend query
        query = "show TBS trend 30 days"
        intent, params = agent._parse_query(query)
        assert intent == "trend_analysis"
        assert params["days"] == 30

        # Test Indonesian daily query
        query = "tampilkan TBS kemarin"
        intent, params = agent._parse_query(query)
        assert intent == "daily_tbs"

    def test_language_detection(self, agent):
        """Test Indonesian language detection"""
        # Test Indonesian query
        assert agent._is_indonesian_query("tampilkan TBS kemarin") == True
        assert agent._is_indonesian_query("cek anomali TBS") == True
        assert agent._is_indonesian_query("perbandingan TBS") == True

        # Test English query
        assert agent._is_indonesian_query("show today's TBS") == False
        assert agent._is_indonesian_query("check anomalies") == False

    def test_close(self, agent):
        """Test close method"""
        agent.close()
        # Should not raise any errors
        assert True

class TestTBSAnalyzer:
    """Test suite for TBS Analyzer"""

    def test_calculate_tbs_efficiency(self):
        """Test TBS efficiency calculation"""
        analyzer = TBSAnalyzer()

        # Test case 1: 85% efficiency
        result = analyzer.calculate_tbs_efficiency(100000, 85000)
        assert result == 0.85

        # Test case 2: 100% efficiency
        result = analyzer.calculate_tbs_efficiency(50000, 50000)
        assert result == 1.0

        # Test case 3: Zero TBS received
        result = analyzer.calculate_tbs_efficiency(0, 10000)
        assert result == 0.0

        # Test case 4: Rounding
        result = analyzer.calculate_tbs_efficiency(100000, 84567)
        assert result == round(84567 / 100000, 4)

class TestTBSProductionTools:
    """Test suite for TBS Production Tools"""

    @pytest.fixture
    def tools(self):
        """Create tools instance for testing"""
        with patch('tools.production_tools.TBSAnalyzer') as mock_analyzer, \
             patch('tools.production_tools.ETLPipeline') as mock_etl:

            mock_analyzer_instance = Mock()
            mock_etl_instance = Mock()

            mock_analyzer.return_value = mock_analyzer_instance
            mock_etl.return_value = mock_etl_instance

            tools = TBSProductionTools()
            tools.analyzer = mock_analyzer_instance
            tools.etl = mock_etl_instance

            yield tools

            tools.close()

    def test_tools_initialization(self, tools):
        """Test tools initialize correctly"""
        assert tools is not None
        assert tools.analyzer is not None
        assert tools.etl is not None

    def test_get_yesterday_tbs(self, tools):
        """Test getting yesterday's TBS"""
        # Mock the analyzer
        tools.analyzer.get_daily_tbs.return_value = {
            "date": "2024-01-14",
            "total_tbs": 640700
        }

        result = tools.get_yesterday_tbs()

        assert "total_tbs" in result
        assert result["total_tbs"] == 640700

    def test_calculate_efficiency(self, tools):
        """Test on-demand efficiency calculation"""
        result = tools.calculate_efficiency(100000, 85000)

        assert "tbs_receive" in result
        assert "ffb_process" in result
        assert "tbs_efficiency" in result
        assert "efficiency_percentage" in result
        assert result["tbs_efficiency"] == 0.85
        assert result["efficiency_percentage"] == 85.0

if __name__ == "__main__":
    pytest.main([__file__, "-v"])
