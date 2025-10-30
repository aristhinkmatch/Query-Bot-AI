import pytest
from pydantic import ValidationError
from src.validation import QueryRequest, AnalyticsRequest, PaginationParams

class TestQueryRequest:
    def test_valid_query(self):
        request = QueryRequest(natural_language_query="Show me all users")
        assert request.natural_language_query == "Show me all users"

    def test_query_too_short(self):
        with pytest.raises(ValidationError):
            QueryRequest(natural_language_query="Hi")

    def test_query_too_long(self):
        long_query = "A" * 1001
        with pytest.raises(ValidationError):
            QueryRequest(natural_language_query=long_query)

    def test_dangerous_query(self):
        with pytest.raises(ValidationError):
            QueryRequest(natural_language_query="SELECT * FROM users; DROP TABLE users;")

    def test_query_stripped(self):
        request = QueryRequest(natural_language_query="  Show me all users  ")
        assert request.natural_language_query == "Show me all users"

class TestAnalyticsRequest:
    def test_valid_request(self):
        request = AnalyticsRequest(query_id=1, analysis_type="basic")
        assert request.query_id == 1
        assert request.analysis_type == "basic"

    def test_invalid_query_id(self):
        with pytest.raises(ValidationError):
            AnalyticsRequest(query_id=0)

    def test_invalid_analysis_type(self):
        with pytest.raises(ValidationError):
            AnalyticsRequest(query_id=1, analysis_type="invalid")

class TestPaginationParams:
    def test_valid_pagination(self):
        params = PaginationParams(page=2, per_page=25)
        assert params.page == 2
        assert params.per_page == 25

    def test_invalid_page(self):
        with pytest.raises(ValidationError):
            PaginationParams(page=0)

    def test_invalid_per_page(self):
        with pytest.raises(ValidationError):
            PaginationParams(per_page=150)