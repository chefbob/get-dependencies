"""Unit tests for rate limiter."""

from datetime import datetime, timedelta
from unittest.mock import Mock, patch

import pytest

from get_dependencies.models import RateLimitStatus
from get_dependencies.rate_limiter import RateLimiter


class TestRateLimiter:
    """Tests for RateLimiter class."""

    def test_initialization(self) -> None:
        """Test rate limiter initialization."""
        limiter = RateLimiter(token="test-token")
        assert limiter.token == "test-token"
        assert limiter.base_url == "https://api.github.com"
        assert "Bearer test-token" in limiter.headers["Authorization"]

    @patch("requests.get")
    def test_check_rate_limit(self, mock_get: Mock) -> None:
        """Test checking rate limit from API."""
        # Mock API response
        mock_response = Mock()
        mock_response.json.return_value = {
            "resources": {
                "core": {
                    "limit": 5000,
                    "remaining": 4500,
                    "used": 500,
                    "reset": 1234567890,
                }
            }
        }
        mock_get.return_value = mock_response

        limiter = RateLimiter(token="test-token")
        rate_limit = limiter.check_rate_limit()

        assert rate_limit.limit == 5000
        assert rate_limit.remaining == 4500
        assert rate_limit.used == 500
        assert isinstance(rate_limit.reset_timestamp, datetime)

    def test_parse_rate_limit_from_headers(self) -> None:
        """Test parsing rate limit from response headers."""
        headers = {
            "x-ratelimit-limit": "5000",
            "x-ratelimit-remaining": "3000",
            "x-ratelimit-used": "2000",
            "x-ratelimit-reset": "1234567890",
        }

        limiter = RateLimiter(token="test-token")
        rate_limit = limiter.parse_rate_limit_from_headers(headers)

        assert rate_limit is not None
        assert rate_limit.limit == 5000
        assert rate_limit.remaining == 3000
        assert rate_limit.used == 2000

    def test_parse_rate_limit_missing_headers(self) -> None:
        """Test parsing returns None when headers missing."""
        limiter = RateLimiter(token="test-token")
        rate_limit = limiter.parse_rate_limit_from_headers({})
        assert rate_limit is None

    def test_should_wait_below_threshold(self) -> None:
        """Test should_wait returns True when below threshold."""
        rate_limit = RateLimitStatus(
            limit=5000,
            remaining=400,  # 8% remaining
            reset_timestamp=datetime.now() + timedelta(hours=1),
            used=4600,
        )

        limiter = RateLimiter(token="test-token")
        assert limiter.should_wait(rate_limit, threshold=0.1) is True

    def test_should_wait_above_threshold(self) -> None:
        """Test should_wait returns False when above threshold."""
        rate_limit = RateLimitStatus(
            limit=5000,
            remaining=1000,  # 20% remaining
            reset_timestamp=datetime.now() + timedelta(hours=1),
            used=4000,
        )

        limiter = RateLimiter(token="test-token")
        assert limiter.should_wait(rate_limit, threshold=0.1) is False

    def test_should_wait_custom_threshold(self) -> None:
        """Test should_wait with custom threshold."""
        rate_limit = RateLimitStatus(
            limit=5000,
            remaining=200,  # 4% remaining
            reset_timestamp=datetime.now() + timedelta(hours=1),
            used=4800,
        )

        limiter = RateLimiter(token="test-token")
        # Should wait with 5% threshold
        assert limiter.should_wait(rate_limit, threshold=0.05) is True
        # Should not wait with 3% threshold
        assert limiter.should_wait(rate_limit, threshold=0.03) is False

    def test_get_wait_time_future_reset(self) -> None:
        """Test calculating wait time for future reset."""
        reset_time = datetime.now() + timedelta(minutes=15)
        rate_limit = RateLimitStatus(
            limit=5000,
            remaining=0,
            reset_timestamp=reset_time,
            used=5000,
        )

        limiter = RateLimiter(token="test-token")
        wait_seconds = limiter.get_wait_time(rate_limit)

        # Should be approximately 900 seconds (15 minutes)
        assert 890 <= wait_seconds <= 910

    def test_get_wait_time_past_reset(self) -> None:
        """Test wait time is 0 for past reset time."""
        reset_time = datetime.now() - timedelta(minutes=5)
        rate_limit = RateLimitStatus(
            limit=5000,
            remaining=5000,
            reset_timestamp=reset_time,
            used=0,
        )

        limiter = RateLimiter(token="test-token")
        wait_seconds = limiter.get_wait_time(rate_limit)

        assert wait_seconds == 0.0

    @patch("time.sleep")
    def test_wait_for_rate_limit(self, mock_sleep: Mock) -> None:
        """Test waiting for rate limit reset."""
        reset_time = datetime.now() + timedelta(seconds=30)
        rate_limit = RateLimitStatus(
            limit=5000,
            remaining=0,
            reset_timestamp=reset_time,
            used=5000,
        )

        limiter = RateLimiter(token="test-token")
        limiter.wait_for_rate_limit(rate_limit)

        # Should sleep for approximately 30 seconds + 1 second buffer
        assert mock_sleep.called
        sleep_time = mock_sleep.call_args[0][0]
        assert 29 <= sleep_time <= 33

    @patch("time.sleep")
    def test_wait_for_rate_limit_no_wait_needed(self, mock_sleep: Mock) -> None:
        """Test no wait when reset time has passed."""
        reset_time = datetime.now() - timedelta(seconds=10)
        rate_limit = RateLimitStatus(
            limit=5000,
            remaining=5000,
            reset_timestamp=reset_time,
            used=0,
        )

        limiter = RateLimiter(token="test-token")
        limiter.wait_for_rate_limit(rate_limit)

        # Should not sleep
        mock_sleep.assert_not_called()

    @patch("time.sleep")
    def test_wait_with_backoff(self, mock_sleep: Mock) -> None:
        """Test exponential backoff."""
        limiter = RateLimiter(token="test-token")

        # Attempt 0: 2^0 = 1 second
        limiter.wait_with_backoff(0)
        mock_sleep.assert_called_with(1)

        # Attempt 2: 2^2 = 4 seconds
        limiter.wait_with_backoff(2)
        mock_sleep.assert_called_with(4)

        # Attempt 5: 2^5 = 32 seconds
        limiter.wait_with_backoff(5)
        mock_sleep.assert_called_with(32)

    @patch("time.sleep")
    def test_wait_with_backoff_max_wait(self, mock_sleep: Mock) -> None:
        """Test backoff respects maximum wait time."""
        limiter = RateLimiter(token="test-token")

        # Attempt 10: 2^10 = 1024, but max is 60
        limiter.wait_with_backoff(10, max_wait=60)
        mock_sleep.assert_called_with(60)
