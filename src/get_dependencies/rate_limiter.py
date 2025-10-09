"""GitHub API rate limit management."""

import logging
import time
from datetime import datetime
from typing import Optional

import requests

from get_dependencies.models import RateLimitStatus

logger = logging.getLogger(__name__)


class RateLimiter:
    """Track and manage GitHub API rate limits."""

    def __init__(self, token: str, base_url: str = "https://api.github.com") -> None:
        """Initialize rate limiter.

        Args:
            token: GitHub authentication token
            base_url: GitHub API base URL
        """
        self.token = token
        self.base_url = base_url
        self.headers = {
            "Authorization": f"Bearer {token}",
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2022-11-28",
        }

    def check_rate_limit(self) -> RateLimitStatus:
        """Query GitHub rate limit endpoint.

        Returns:
            Current rate limit status

        Raises:
            requests.exceptions.RequestException: If API call fails
        """
        url = f"{self.base_url}/rate_limit"
        response = requests.get(url, headers=self.headers, timeout=30)
        response.raise_for_status()

        data = response.json()
        core_limit = data["resources"]["core"]

        reset_timestamp = datetime.fromtimestamp(core_limit["reset"])

        return RateLimitStatus(
            limit=core_limit["limit"],
            remaining=core_limit["remaining"],
            reset_timestamp=reset_timestamp,
            used=core_limit["used"],
        )

    def parse_rate_limit_from_headers(self, headers: dict[str, str]) -> Optional[RateLimitStatus]:
        """Parse rate limit information from response headers.

        Args:
            headers: HTTP response headers

        Returns:
            Rate limit status or None if headers not present
        """
        if "x-ratelimit-limit" not in headers:
            return None

        limit = int(headers["x-ratelimit-limit"])
        remaining = int(headers["x-ratelimit-remaining"])
        used = int(headers["x-ratelimit-used"])
        reset_timestamp = datetime.fromtimestamp(int(headers["x-ratelimit-reset"]))

        return RateLimitStatus(
            limit=limit,
            remaining=remaining,
            reset_timestamp=reset_timestamp,
            used=used,
        )

    def should_wait(self, rate_limit: RateLimitStatus, threshold: float = 0.1) -> bool:
        """Determine if we should wait before making more requests.

        Args:
            rate_limit: Current rate limit status
            threshold: Remaining percentage threshold (default 10%)

        Returns:
            True if we should wait, False otherwise
        """
        return rate_limit.remaining < (rate_limit.limit * threshold)

    def get_wait_time(self, rate_limit: RateLimitStatus) -> float:
        """Calculate seconds until rate limit resets.

        Args:
            rate_limit: Current rate limit status

        Returns:
            Seconds until reset (0 if already reset)
        """
        now = datetime.now()
        if rate_limit.reset_timestamp <= now:
            return 0.0

        wait_seconds = (rate_limit.reset_timestamp - now).total_seconds()
        return max(0.0, wait_seconds)

    def wait_for_rate_limit(self, rate_limit: RateLimitStatus) -> None:
        """Sleep until rate limit resets.

        Args:
            rate_limit: Current rate limit status
        """
        wait_seconds = self.get_wait_time(rate_limit)

        if wait_seconds > 0:
            logger.warning(
                f"Rate limit approaching. Waiting {wait_seconds:.0f} seconds until reset at "
                f"{rate_limit.reset_timestamp.strftime('%H:%M:%S')}"
            )
            time.sleep(wait_seconds + 1)  # Add 1 second buffer
            logger.info("Rate limit reset. Resuming requests.")

    def wait_with_backoff(self, attempt: int, max_wait: int = 60) -> None:
        """Sleep with exponential backoff.

        Args:
            attempt: Current attempt number (0-indexed)
            max_wait: Maximum wait time in seconds
        """
        wait_seconds = min(2**attempt, max_wait)
        logger.info(f"Backing off for {wait_seconds} seconds (attempt {attempt + 1})")
        time.sleep(wait_seconds)
