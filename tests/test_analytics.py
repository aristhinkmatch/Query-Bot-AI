import pytest
import pandas as pd
from src.analytics import AnalyticsEngine

class TestAnalyticsEngine:
    @pytest.fixture
    def engine(self):
        return AnalyticsEngine()

    def test_process_data_json(self, engine):
        json_data = '[{"name": "Alice", "age": 30}, {"name": "Bob", "age": 25}]'
        df = engine.process_data(json_data)
        assert isinstance(df, pd.DataFrame)
        assert len(df) == 2
        assert "name" in df.columns
        assert "age" in df.columns

    def test_generate_basic_stats(self, engine):
        df = pd.DataFrame({"value": [1, 2, 3, 4, 5]})
        stats = engine.generate_basic_stats(df)
        assert "value" in stats
        assert "mean" in stats["value"]
        assert stats["value"]["mean"] == 3.0

    def test_perform_analysis_basic(self, engine):
        data = '[{"x": 1, "y": 2}, {"x": 2, "y": 4}]'
        result = engine.perform_analysis(data, "basic")
        assert "data_shape" in result
        assert "statistics" in result
        assert "visualization" in result