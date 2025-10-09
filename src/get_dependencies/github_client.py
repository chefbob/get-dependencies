"""GitHub API client for repository and SBOM fetching."""

import logging
import time
from typing import List, Optional

import requests

from get_dependencies.models import Repository

logger = logging.getLogger(__name__)


class GitHubClient:
    """Client for interacting with GitHub REST API."""

    def __init__(self, token: str, base_url: str = "https://api.github.com", rate_limiter=None) -> None:
        """Initialize GitHub client.

        Args:
            token: GitHub authentication token
            base_url: GitHub API base URL
            rate_limiter: Optional RateLimiter instance for automatic rate limit handling
        """
        self.token = token
        self.base_url = base_url
        self.headers = {
            "Authorization": f"Bearer {token}",
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2022-11-28",
        }
        self.session = requests.Session()
        self.session.headers.update(self.headers)
        self.rate_limiter = rate_limiter

    def _make_request(self, url: str, params: Optional[dict] = None, timeout: int = 30, max_retries: int = 3) -> requests.Response:
        """Make a GitHub API request with automatic rate limit handling and retries.

        Args:
            url: Request URL
            params: Optional query parameters
            timeout: Request timeout in seconds
            max_retries: Maximum number of retries for 500 errors (default: 3)

        Returns:
            Response object

        Raises:
            requests.exceptions.HTTPError: If request fails after all retries
        """
        last_error = None

        for attempt in range(max_retries):
            try:
                # Check rate limit before making request if rate_limiter is available
                if self.rate_limiter:
                    try:
                        rate_limit = self.rate_limiter.check_rate_limit()
                        if self.rate_limiter.should_wait(rate_limit):
                            logger.warning(f"Rate limit low ({rate_limit.remaining}/{rate_limit.limit}), waiting...")
                            self.rate_limiter.wait_for_rate_limit(rate_limit)
                    except Exception as e:
                        # Don't fail if rate limit check fails, just log and continue
                        logger.debug(f"Rate limit check failed: {e}")

                response = self.session.get(url, params=params, timeout=timeout)

                # Check for 500 errors and retry
                if response.status_code >= 500 and response.status_code < 600:
                    if attempt < max_retries - 1:
                        wait_time = 10  # Wait 10 seconds as requested
                        logger.warning(
                            f"Server error {response.status_code} for {url}, "
                            f"retrying in {wait_time}s (attempt {attempt + 1}/{max_retries})"
                        )
                        time.sleep(wait_time)
                        continue
                    else:
                        # Last attempt, let it raise
                        response.raise_for_status()

                # Check rate limit from response headers
                if self.rate_limiter and response.status_code != 404:
                    rate_status = self.rate_limiter.parse_rate_limit_from_headers(dict(response.headers))
                    if rate_status and self.rate_limiter.should_wait(rate_status):
                        logger.warning(
                            f"Rate limit low after request ({rate_status.remaining}/{rate_status.limit}), waiting..."
                        )
                        self.rate_limiter.wait_for_rate_limit(rate_status)

                return response

            except requests.exceptions.HTTPError as e:
                last_error = e
                # If it's a 5xx error and we have retries left, continue
                if e.response and e.response.status_code >= 500 and e.response.status_code < 600 and attempt < max_retries - 1:
                    wait_time = 10
                    logger.warning(
                        f"Server error {e.response.status_code} for {url}, "
                        f"retrying in {wait_time}s (attempt {attempt + 1}/{max_retries})"
                    )
                    time.sleep(wait_time)
                    continue
                else:
                    raise

            except requests.exceptions.RequestException as e:
                last_error = e
                # For network errors, retry with exponential backoff
                if attempt < max_retries - 1:
                    wait_time = min(2 ** attempt, 10)  # Cap at 10 seconds
                    logger.warning(
                        f"Request error for {url}: {e}, "
                        f"retrying in {wait_time}s (attempt {attempt + 1}/{max_retries})"
                    )
                    time.sleep(wait_time)
                    continue
                else:
                    raise

        # Should not reach here, but just in case
        if last_error:
            raise last_error
        raise RuntimeError(f"Failed to complete request to {url} after {max_retries} attempts")

    def detect_account_type(self, account: str) -> str:
        """Detect if account is a user or organization.

        Args:
            account: GitHub account name

        Returns:
            "user" or "org"

        Raises:
            requests.exceptions.HTTPError: If account not found
        """
        # Try organization endpoint first
        try:
            url = f"{self.base_url}/orgs/{account}"
            response = self._make_request(url)
            response.raise_for_status()
            logger.debug(f"{account} is an organization")
            return "org"
        except requests.exceptions.HTTPError as e:
            if e.response.status_code == 404:
                # Not an org, try user
                try:
                    url = f"{self.base_url}/users/{account}"
                    response = self._make_request(url)
                    response.raise_for_status()
                    logger.debug(f"{account} is a user")
                    return "user"
                except requests.exceptions.HTTPError:
                    # Neither org nor user
                    raise ValueError(f"Account not found: {account}") from e
            else:
                raise

    def list_repositories(self, account: str, account_type: str = None) -> List[Repository]:
        """Fetch all repositories from a GitHub account (user or organization).

        Args:
            account: Account name (user or organization)
            account_type: Optional account type ("user" or "org"). Auto-detected if None.

        Returns:
            List of Repository objects (excluding archived repos)

        Raises:
            requests.exceptions.HTTPError: If API call fails
            ValueError: If account not found
        """
        # Auto-detect account type if not provided
        if account_type is None:
            account_type = self.detect_account_type(account)

        if account_type == "org":
            return self._list_org_repositories(account)
        else:
            return self._list_user_repositories(account)

    def list_organization_repositories(self, org: str) -> List[Repository]:
        """Fetch all repositories from a GitHub organization.

        Deprecated: Use list_repositories() instead for unified interface.

        Args:
            org: Organization name

        Returns:
            List of Repository objects (excluding archived repos)

        Raises:
            requests.exceptions.HTTPError: If API call fails
        """
        return self._list_org_repositories(org)

    def _list_org_repositories(self, org: str) -> List[Repository]:
        """Internal: Fetch repositories from organization."""
        repositories = []
        url = f"{self.base_url}/orgs/{org}/repos"
        params = {"type": "all", "per_page": 100}

        logger.info(f"Fetching repositories for organization: {org}")

        while url:
            response = self._make_request(url, params=params)
            response.raise_for_status()

            repos_data = response.json()

            for repo_data in repos_data:
                # Skip archived repositories
                if repo_data.get("archived", False):
                    logger.debug(f"Skipping archived repository: {repo_data['full_name']}")
                    continue

                repo = Repository(
                    owner=repo_data["owner"]["login"],
                    name=repo_data["name"],
                    full_name=repo_data["full_name"],
                    is_archived=repo_data.get("archived", False),
                    default_branch=repo_data.get("default_branch", "main"),
                    visibility=repo_data.get("visibility", "public"),
                    has_dependency_graph=True,  # Assume true, will handle errors
                )
                repositories.append(repo)

            # Handle pagination
            url = self._get_next_page_url(response.headers.get("Link", ""))
            params = {}  # Clear params for subsequent requests

        logger.info(f"Found {len(repositories)} active repositories")
        return repositories

    def _list_user_repositories(self, user: str) -> List[Repository]:
        """Internal: Fetch repositories from user account."""
        repositories = []
        # Use /user/repos (authenticated user) to get private repos
        url = f"{self.base_url}/user/repos"
        params = {"visibility": "all", "affiliation": "owner,collaborator,organization_member", "per_page": 100}

        logger.info(f"Fetching repositories for user: {user}")

        while url:
            response = self._make_request(url, params=params)
            response.raise_for_status()

            repos_data = response.json()

            for repo_data in repos_data:
                # Skip archived repositories
                if repo_data.get("archived", False):
                    logger.debug(f"Skipping archived repository: {repo_data['full_name']}")
                    continue

                # Skip forked repositories for users (optional filtering)
                # Uncomment if you want to exclude forks:
                # if repo_data.get("fork", False):
                #     logger.debug(f"Skipping forked repository: {repo_data['full_name']}")
                #     continue

                repo = Repository(
                    owner=repo_data["owner"]["login"],
                    name=repo_data["name"],
                    full_name=repo_data["full_name"],
                    is_archived=repo_data.get("archived", False),
                    default_branch=repo_data.get("default_branch", "main"),
                    visibility=repo_data.get("visibility", "public"),
                    has_dependency_graph=True,  # Assume true, will handle errors
                )
                repositories.append(repo)

            # Handle pagination
            url = self._get_next_page_url(response.headers.get("Link", ""))
            params = {}  # Clear params for subsequent requests

        logger.info(f"Found {len(repositories)} active repositories")
        return repositories

    def fetch_sbom(self, owner: str, repo: str) -> dict:
        """Fetch SBOM for a repository.

        Args:
            owner: Repository owner
            repo: Repository name

        Returns:
            SBOM JSON dictionary

        Raises:
            requests.exceptions.HTTPError: For 403 (no dependency graph), 404 (not found), or 500 errors after retries
        """
        url = f"{self.base_url}/repos/{owner}/{repo}/dependency-graph/sbom"
        logger.debug(f"Fetching SBOM for {owner}/{repo}")

        try:
            # _make_request handles retries for 500 errors automatically
            response = self._make_request(url, max_retries=3)
            response.raise_for_status()
            data = response.json()
            # GitHub API wraps SBOM in {"sbom": {...}} structure
            return data.get("sbom", data)

        except requests.exceptions.HTTPError as e:
            if e.response and e.response.status_code == 403:
                logger.warning(f"Dependency graph disabled for {owner}/{repo}")
            elif e.response and e.response.status_code == 404:
                logger.warning(f"Repository not found: {owner}/{repo}")
            elif e.response and e.response.status_code >= 500:
                logger.warning(f"Server error fetching SBOM for {owner}/{repo} after retries")
            raise

    def _get_next_page_url(self, link_header: str) -> str:
        """Parse Link header to find next page URL.

        Args:
            link_header: Link header value

        Returns:
            Next page URL or empty string
        """
        if not link_header:
            return ""

        # Parse Link header: <url>; rel="next", <url>; rel="last"
        links = link_header.split(",")
        for link in links:
            parts = link.split(";")
            if len(parts) == 2:
                url = parts[0].strip().strip("<>")
                rel = parts[1].strip()
                if 'rel="next"' in rel:
                    return url

        return ""
