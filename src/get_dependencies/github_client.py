"""GitHub API client for repository and SBOM fetching."""

import logging
import time
from typing import List

import requests

from get_dependencies.models import Repository
from get_dependencies.rate_limiter import RateLimiter

logger = logging.getLogger(__name__)


class GitHubClient:
    """Client for interacting with GitHub REST API."""

    def __init__(self, token: str, base_url: str = "https://api.github.com") -> None:
        """Initialize GitHub client.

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
        self.session = requests.Session()
        self.session.headers.update(self.headers)
        self.rate_limiter = RateLimiter(token, base_url)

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
            response = self.session.get(url, timeout=30)
            response.raise_for_status()
            logger.debug(f"{account} is an organization")
            return "org"
        except requests.exceptions.HTTPError as e:
            if e.response.status_code == 404:
                # Not an org, try user
                try:
                    url = f"{self.base_url}/users/{account}"
                    response = self.session.get(url, timeout=30)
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
            response = self._make_request_with_rate_limit(url, params)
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
            response = self._make_request_with_rate_limit(url, params)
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

    def fetch_sbom(self, owner: str, repo: str, max_retries: int = 3) -> dict:
        """Fetch SBOM for a repository.

        Args:
            owner: Repository owner
            repo: Repository name
            max_retries: Maximum number of retries for 503 errors

        Returns:
            SBOM JSON dictionary

        Raises:
            requests.exceptions.HTTPError: For 403 (no dependency graph), 404 (not found)
            RuntimeError: If SBOM generation times out after retries
        """
        url = f"{self.base_url}/repos/{owner}/{repo}/dependency-graph/sbom"
        logger.debug(f"Fetching SBOM for {owner}/{repo}")

        for attempt in range(max_retries):
            try:
                response = self._make_request_with_rate_limit(url)
                response.raise_for_status()
                data = response.json()
                # GitHub API wraps SBOM in {"sbom": {...}} structure
                return data.get("sbom", data)

            except requests.exceptions.HTTPError as e:
                if e.response.status_code == 503:
                    # SBOM still generating, retry with backoff
                    if attempt < max_retries - 1:
                        wait_time = 2 ** (attempt + 1)
                        logger.debug(
                            f"SBOM generating for {owner}/{repo}, retrying in {wait_time}s"
                        )
                        time.sleep(wait_time)
                        continue
                    else:
                        raise RuntimeError(
                            f"SBOM generation timed out for {owner}/{repo}"
                        ) from e
                elif e.response.status_code == 403:
                    logger.warning(f"Dependency graph disabled for {owner}/{repo}")
                    raise
                elif e.response.status_code == 404:
                    logger.warning(f"Repository not found: {owner}/{repo}")
                    raise
                else:
                    raise

        # Should not reach here
        raise RuntimeError(f"Failed to fetch SBOM for {owner}/{repo}")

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

    def _make_request_with_rate_limit(self, url: str, params: dict = None) -> requests.Response:
        """Make request with rate limit handling."""
        for attempt in range(3):
            try:
                response = self.session.get(url, params=params, timeout=30)
                
                # Check rate limit from headers
                rate_limit = self.rate_limiter.parse_rate_limit_from_headers(response.headers)
                if rate_limit and self.rate_limiter.should_wait(rate_limit):
                    self.rate_limiter.wait_for_rate_limit(rate_limit)
                
                if response.status_code == 429:
                    retry_after = int(response.headers.get('retry-after', 60))
                    logger.warning(f"Rate limited. Waiting {retry_after}s")
                    time.sleep(retry_after)
                    continue
                
                if response.status_code >= 500 and attempt < 2:
                    logger.warning(f"Server error {response.status_code}. Retrying in 5s (attempt {attempt + 1}/2)")
                    time.sleep(10)
                    continue
                    
                return response
            except requests.exceptions.RequestException as e:
                if attempt == 2:
                    raise
                self.rate_limiter.wait_with_backoff(attempt)
        
        raise requests.exceptions.HTTPError("Max retries exceeded")
