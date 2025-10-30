import pytest
from unittest.mock import patch
from src.auth import AuthService
from fastapi import HTTPException

class TestAuthService:
    @pytest.fixture
    def auth_service(self):
        return AuthService()

    def test_create_access_token(self, auth_service):
        token = auth_service.create_access_token({"user": "test"})
        assert isinstance(token, str)
        assert len(token) > 0

    def test_verify_valid_token(self, auth_service):
        data = {"user": "test"}
        token = auth_service.create_access_token(data)
        decoded = auth_service.verify_token(token)
        assert decoded["user"] == "test"

    def test_verify_invalid_token(self, auth_service):
        with pytest.raises(HTTPException) as exc_info:
            auth_service.verify_token("invalid_token")
        assert exc_info.value.status_code == 401

    @patch('src.auth.datetime')
    def test_verify_expired_token(self, mock_datetime, auth_service):
        import datetime
        # Mock expired time
        mock_datetime.datetime.utcnow.return_value = datetime.datetime(2024, 1, 1, 12, 0, 0)
        mock_datetime.timedelta = datetime.timedelta

        # Create token that expires in 1 minute
        past_time = datetime.datetime(2024, 1, 1, 11, 58, 0)  # 2 minutes ago
        with patch.object(auth_service, 'create_access_token') as mock_create:
            mock_create.return_value = "expired_token"

            with patch('jwt.decode') as mock_decode:
                mock_decode.return_value = {"exp": past_time.timestamp()}

                with pytest.raises(HTTPException) as exc_info:
                    auth_service.verify_token("expired_token")
                assert exc_info.value.status_code == 401