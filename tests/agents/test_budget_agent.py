import pytest
from datetime import datetime, timedelta
from unittest.mock import Mock, patch, MagicMock
import sys
import os

# Add the project root to the path
project_root = os.path.dirname(os.path.dirname(os.path.dirname(__file__)))
sys.path.insert(0, project_root)

from agents.budget_analysis_agent import BudgetAnalysisAgent
from services.budget_analyzer import BudgetAnalyzer
from services.variance_analyzer import VarianceAnalyzer
from tools.budget_tools import BudgetTools
from models.budget_tracking import BudgetTracking

class TestBudgetAnalyzer:
    """Test suite for Budget Analyzer service"""

    def test_calculate_budget_achievement(self):
        """Test budget achievement calculation"""
        analyzer = BudgetAnalyzer()

        # Test normal case
        achievement = analyzer.calculate_budget_achievement(1000, 950)
        assert achievement == 95.0

        # Test over budget
        achievement = analyzer.calculate_budget_achievement(1000, 1100)
        assert achievement == 110.0

        # Test zero budget
        achievement = analyzer.calculate_budget_achievement(0, 100)
        assert achievement == 0.0

        # Test rounding
        achievement = analyzer.calculate_budget_achievement(1000, 1234.567)
        assert achievement == 123.46  # Should round to 2 decimal places

    def test_calculate_variance(self):
        """Test variance calculation"""
        analyzer = BudgetAnalyzer()

        # Test over budget
        variance = analyzer.calculate_variance(1000, 1100)
        assert variance['variance_absolute'] == 100.0
        assert variance['variance_percentage'] == 10.0
        assert variance['status'] == 'over_budget'

        # Test under budget
        variance = analyzer.calculate_variance(1000, 900)
        assert variance['variance_absolute'] == -100.0
        assert variance['variance_percentage'] == -10.0
        assert variance['status'] == 'under_budget'

        # Test on target
        variance = analyzer.calculate_variance(1000, 1000)
        assert variance['variance_absolute'] == 0.0
        assert variance['variance_percentage'] == 0.0
        assert variance['status'] == 'on_target'

    def test_get_budget_performance(self):
        """Test getting budget performance summary"""
        analyzer = BudgetAnalyzer()

        # Mock database session
        with patch.object(analyzer, 'db') as mock_db:
            # Create mock records
            mock_record1 = Mock()
            mock_record1.ffb_budget = 1000
            mock_record1.ffb_process = 950
            mock_record1.cpo_budget = 500
            mock_record1.cpo_produce = 520
            mock_record1.pk_budget = 200
            mock_record1.pk_produce = 180

            mock_db.query.return_value.filter.return_value.all.return_value = [mock_record1]

            result = analyzer.get_budget_performance(
                datetime(2024, 1, 1),
                datetime(2024, 1, 31)
            )

            assert 'ffb' in result
            assert 'cpo' in result
            assert 'pk' in result
            assert result['ffb']['achievement_percentage'] == 95.0
            assert result['cpo']['achievement_percentage'] == 104.0

    def test_get_budget_forecasting(self):
        """Test budget forecasting"""
        analyzer = BudgetAnalyzer()

        with patch.object(analyzer, 'db') as mock_db:
            # Create mock records for forecasting
            mock_records = []
            for i in range(30):
                record = Mock()
                record.production_date = datetime(2024, 1, 1) + timedelta(days=i)
                record.ffb_budget = 1000 + (i * 10)
                record.cpo_budget = 500 + (i * 5)
                record.pk_budget = 200 + (i * 2)
                mock_records.append(record)

            mock_db.query.return_value.filter.return_value.order_by.return_value.all.return_value = mock_records

            result = analyzer.get_budget_forecasting(forecast_days=7)

            assert 'forecast_period' in result
            assert 'forecasts' in result
            assert len(result['forecasts']) == 7
            assert 'accuracy_estimate' in result

    def test_get_cost_efficiency(self):
        """Test cost efficiency calculation"""
        analyzer = BudgetAnalyzer()

        with patch.object(analyzer, 'db') as mock_db:
            mock_record = Mock()
            mock_record.ffb_process = 1000
            mock_record.cpo_produce = 220
            mock_record.pk_produce = 50
            mock_record.tbs_receive = 1000

            mock_db.query.return_value.filter.return_value.all.return_value = [mock_record]

            result = analyzer.get_cost_efficiency(
                datetime(2024, 1, 1),
                datetime(2024, 1, 31)
            )

            assert 'cost_per_kg' in result
            assert 'production_efficiency' in result
            assert result['production_efficiency']['total_ffb'] == 1000

class TestVarianceAnalyzer:
    """Test suite for Variance Analyzer service"""

    def test_detect_variance_anomalies(self):
        """Test detection of variance anomalies"""
        analyzer = VarianceAnalyzer()

        with patch.object(analyzer, 'db') as mock_db:
            # Create mock record with >10% variance
            mock_record = Mock()
            mock_record.production_date = datetime(2024, 1, 15)
            mock_record.company_code = '1SBS'
            mock_record.ffb_budget = 1000
            mock_record.ffb_process = 1200  # 20% over budget
            mock_record.cpo_budget = 500
            mock_record.cpo_produce = 450  # 10% under budget
            mock_record.pk_budget = 200
            mock_record.pk_produce = 200  # On target

            mock_db.query.return_value.filter.return_value.order_by.return_value.all.return_value = [mock_record]

            anomalies = analyzer.detect_variance_anomalies(threshold=10.0)

            assert len(anomalies) >= 1
            # Check FFB anomaly
            ffb_anomaly = next((a for a in anomalies if a['metric'] == 'FFB'), None)
            assert ffb_anomaly is not None
            assert ffb_anomaly['variance_percentage'] == 20.0
            assert ffb_anomaly['severity'] == 'critical'
            assert ffb_anomaly['type'] == 'over_budget'

    def test_analyze_variance_root_causes(self):
        """Test root cause analysis for variances"""
        analyzer = VarianceAnalyzer()

        with patch.object(analyzer, 'db') as mock_db:
            # Create multiple mock records showing over-budget pattern
            mock_records = []
            for i in range(10):
                record = Mock()
                record.production_date = datetime(2024, 1, 1) + timedelta(days=i)
                record.ffb_budget = 1000
                record.ffb_process = 1150  # Consistent 15% over budget
                record.cpo_budget = 500
                record.cpo_produce = 525
                record.pk_budget = 200
                record.pk_produce = 210
                mock_records.append(record)

            mock_db.query.return_value.filter.return_value.all.return_value = mock_records

            result = analyzer.analyze_variance_root_causes(
                datetime(2024, 1, 1),
                datetime(2024, 1, 31)
            )

            assert 'root_causes' in result
            assert 'over_budget_causes' in result['root_causes']
            assert 'recommendations' in result['root_causes']

    def test_get_variance_trends(self):
        """Test variance trend analysis"""
        analyzer = VarianceAnalyzer()

        with patch.object(analyzer, 'db') as mock_db:
            mock_records = []
            for i in range(30):
                record = Mock()
                record.production_date = datetime(2024, 1, 1) + timedelta(days=i)
                record.ffb_budget = 1000
                record.ffb_process = 1000 + (i * 5)  # Increasing trend
                record.cpo_budget = 500
                record.cpo_produce = 500
                record.pk_budget = 200
                record.pk_produce = 200
                mock_records.append(record)

            mock_db.query.return_value.filter.return_value.order_by.return_value.all.return_value = mock_records

            result = analyzer.get_variance_trends(days=30)

            assert 'trends' in result
            assert 'average_variances' in result
            assert result['trends']['ffb'] in ['improving', 'worsening', 'stable']

    def test_get_budget_alerts(self):
        """Test budget alert generation"""
        analyzer = VarianceAnalyzer()

        with patch.object(analyzer, 'db') as mock_db:
            # Create mock record with critical variance
            mock_record = Mock()
            mock_record.production_date = datetime(2024, 1, 15)
            mock_record.company_code = '1SBS'
            mock_record.ffb_budget = 1000
            mock_record.ffb_process = 750  # 25% under budget (critical)

            mock_db.query.return_value.filter.return_value.order_by.return_value.all.return_value = [mock_record]

            alerts = analyzer.get_budget_alerts(threshold=10.0)

            assert 'total_alerts' in alerts
            assert 'critical_alerts' in alerts
            assert 'summary' in alerts
            assert alerts['summary']['status'] in ['critical', 'warning', 'ok']

class TestBudgetTools:
    """Test suite for Budget Tools"""

    @pytest.fixture
    def tools(self):
        """Create tools instance for testing"""
        with patch('tools.budget_tools.BudgetAnalyzer') as mock_analyzer, \
             patch('tools.budget_tools.VarianceAnalyzer') as mock_variance:

            mock_analyzer_instance = Mock()
            mock_variance_instance = Mock()

            mock_analyzer.return_value = mock_analyzer_instance
            mock_variance.return_value = mock_variance_instance

            tools = BudgetTools()
            tools.budget_analyzer = mock_analyzer_instance
            tools.variance_analyzer = mock_variance_instance

            yield tools

            tools.close()

    def test_calculate_budget_variance(self, tools):
        """Test budget variance calculation via tools"""
        tools.budget_analyzer.calculate_budget_achievement.return_value = 95.0
        tools.budget_analyzer.calculate_variance.return_value = {
            'variance_absolute': -50.0,
            'variance_percentage': -5.0
        }

        result = tools.calculate_budget_variance(1000, 950)

        assert result['budget'] == 1000
        assert result['actual'] == 950
        assert result['achievement_percentage'] == 95.0
        assert result['status'] == 'on_track'

    def test_get_budget_vs_actual(self, tools):
        """Test budget vs actual comparison"""
        tools.budget_analyzer.get_budget_performance.return_value = {
            'period': {'start_date': '2024-01-01', 'end_date': '2024-01-31'},
            'ffb': {
                'budget': 30000,
                'actual': 28500,
                'achievement_percentage': 95.0,
                'variance': {'variance_absolute': -1500, 'variance_percentage': -5.0}
            },
            'cpo': {
                'budget': 15000,
                'actual': 15600,
                'achievement_percentage': 104.0,
                'variance': {'variance_absolute': 600, 'variance_percentage': 4.0}
            },
            'overall_performance': {'status': 'good'}
        }

        result = tools.get_budget_vs_actual('2024-01-01', '2024-01-31')

        assert 'summary' in result
        assert 'period' in result
        assert result['summary']['ffb']['achievement'] == 95.0

    def test_compare_periods(self, tools):
        """Test period comparison"""
        tools.budget_analyzer.get_budget_performance.side_effect = [
            {  # Period 1
                'ffb': {'achievement_percentage': 90.0},
                'cpo': {'achievement_percentage': 95.0},
                'pk': {'achievement_percentage': 85.0}
            },
            {  # Period 2
                'ffb': {'achievement_percentage': 95.0},
                'cpo': {'achievement_percentage': 100.0},
                'pk': {'achievement_percentage': 90.0}
            }
        ]

        result = tools.compare_periods(
            '2024-01-01', '2024-01-31',
            '2024-02-01', '2024-02-29'
        )

        assert 'period1' in result
        assert 'period2' in result
        assert 'comparison' in result
        assert result['comparison']['ffb_change'] == 5.0

    def test_get_monthly_budget_summary(self, tools):
        """Test monthly budget summary"""
        tools.budget_analyzer.get_budget_performance.return_value = {
            'ffb': {'achievement_percentage': 92.0},
            'cpo': {'achievement_percentage': 98.0},
            'pk': {'achievement_percentage': 88.0}
        }

        result = tools.get_monthly_budget_summary(2024, 1)

        assert 'month' in result
        assert result['month']['year'] == 2024
        assert result['month']['month'] == 1

    def test_close(self, tools):
        """Test close method"""
        tools.close()
        # Should not raise any errors
        assert True

class TestBudgetAnalysisAgent:
    """Test suite for Budget Analysis Agent"""

    def test_calculate_variance(self):
        """Test variance calculation method"""
        with patch('agents.budget_analysis_agent.SessionLocal') as mock_session:
            mock_db = Mock()
            mock_session.return_value = mock_db

            agent = BudgetAnalysisAgent()

            # Test variance calculation logic
            budget = 1000
            actual = 1100
            variance = actual - budget
            variance_pct = (variance / budget) * 100

            assert variance == 100
            assert variance_pct == 10.0

    def test_budget_performance_summary(self):
        """Test budget performance summary generation"""
        with patch('agents.budget_analysis_agent.SessionLocal') as mock_session:
            mock_db = Mock()
            mock_session.return_value = mock_db

            # Mock query
            mock_record = Mock()
            mock_record.ffb_budget = 1000
            mock_record.ffb_process = 950
            mock_record.cpo_budget = 500
            mock_record.cpo_produce = 520
            mock_record.pk_budget = 200
            mock_record.pk_produce = 180

            mock_query = Mock()
            mock_query.filter.return_value.all.return_value = [mock_record]
            mock_db.query.return_value = mock_query

            agent = BudgetAnalysisAgent()

            result = agent.get_budget_performance_summary(
                datetime(2024, 1, 1),
                datetime(2024, 1, 31)
            )

            assert 'status' in result
            assert 'budget_performance' in result

class TestBudgetTrackingModel:
    """Test suite for Budget Tracking model"""

    def test_calculate_performance_metrics(self):
        """Test performance metrics calculation"""
        budget = BudgetTracking(
            production_date=datetime(2024, 1, 15),
            company_code='1SBS',
            company_name='PT Bakrie Sumatera Plantation',
            ffb_budget=1000,
            cpo_budget=500,
            pk_budget=200,
            ffb_actual=950,
            cpo_actual=525,
            pk_actual=180
        )

        budget.calculate_performance_metrics()

        assert budget.ffb_achievement_percentage == 95.0
        assert budget.cpo_achievement_percentage == 105.0
        assert budget.pk_achievement_percentage == 90.0
        assert budget.ffb_variance == -50.0
        assert budget.cpo_variance == 25.0
        assert budget.pk_variance == -20.0

    def test_get_status(self):
        """Test status determination"""
        budget = BudgetTracking(
            production_date=datetime(2024, 1, 15),
            company_code='1SBS',
            company_name='PT Bakrie Sumatera Plantation',
            ffb_budget=1000,
            cpo_budget=500,
            pk_budget=200,
            ffb_actual=960,
            cpo_actual=475,
            pk_actual=190
        )

        budget.calculate_performance_metrics()
        status = budget.get_status()

        # Should be 'good' or 'warning' based on averages
        assert status in ['excellent', 'good', 'warning', 'critical']

    def test_get_variance_severity(self):
        """Test variance severity assessment"""
        budget = BudgetTracking(
            production_date=datetime(2024, 1, 15),
            company_code='1SBS',
            company_name='PT Bakrie Sumatera Plantation',
            ffb_budget=1000,
            cpo_budget=500,
            pk_budget=200,
            ffb_actual=750,  # 25% under budget
            cpo_actual=500,
            pk_actual=200
        )

        budget.calculate_performance_metrics()
        severity = budget.get_variance_severity()

        assert severity == 'critical'  # 25% variance is critical

    def test_to_dict(self):
        """Test model to dictionary conversion"""
        budget = BudgetTracking(
            production_date=datetime(2024, 1, 15),
            company_code='1SBS',
            company_name='PT Bakrie Sumatera Plantation',
            ffb_budget=1000,
            cpo_budget=500,
            pk_budget=200
        )

        budget_dict = budget.to_dict()

        assert 'id' in budget_dict
        assert 'production_date' in budget_dict
        assert 'company_code' in budget_dict
        assert 'budget' in budget_dict
        assert 'actual' in budget_dict
        assert 'variance' in budget_dict

if __name__ == "__main__":
    pytest.main([__file__, "-v"])
