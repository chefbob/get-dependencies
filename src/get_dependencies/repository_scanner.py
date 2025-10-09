"""Repository scanning orchestration."""

import logging
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime
from typing import Dict, List, Tuple

from get_dependencies.dependency_aggregator import DependencyAggregator
from get_dependencies.github_client import GitHubClient
from get_dependencies.models import Dependency, RepositoryError, ScanResult
from get_dependencies.rate_limiter import RateLimiter
from get_dependencies.sbom_parser import SBOMParser

logger = logging.getLogger(__name__)


class RepositoryScanner:
    """Orchestrate scanning of organization repositories."""

    def __init__(
        self,
        github_client: GitHubClient,
        rate_limiter: RateLimiter,
        concurrency: int = 10,
    ) -> None:
        """Initialize repository scanner.

        Args:
            github_client: GitHub API client
            rate_limiter: Rate limit manager
            concurrency: Maximum concurrent scans
        """
        self.github_client = github_client
        self.rate_limiter = rate_limiter
        self.concurrency = concurrency
        self.sbom_parser = SBOMParser(github_token=github_client.token)
        self.aggregator = DependencyAggregator()

    def scan_organization(self, org: str) -> ScanResult:
        """Scan all repositories in an organization.

        Deprecated: Use scan_account() instead for unified interface.

        Args:
            org: Organization name

        Returns:
            ScanResult with aggregated dependencies
        """
        return self.scan_account(org)

    def scan_account(self, account: str) -> ScanResult:
        """Scan all repositories in a GitHub account (user or organization).

        Args:
            account: Account name (user or organization)

        Returns:
            ScanResult with aggregated dependencies
        """
        logger.info(f"Starting scan of account: {account}")

        # Fetch all repositories (auto-detects user vs org)
        repositories = self.github_client.list_repositories(account)
        total_repositories = len(repositories)

        if total_repositories == 0:
            logger.warning(f"No active repositories found in account: {account}")
            return ScanResult(
                organization=account,
                scan_timestamp=datetime.now(),
                total_repositories=0,
                scanned_repositories=0,
                failed_repositories=[],
            )

        # Scan repositories concurrently
        repo_dependencies: Dict[str, Tuple[List[Dependency], List[Dependency]]] = {}
        failed_repositories: List[RepositoryError] = []

        with ThreadPoolExecutor(max_workers=self.concurrency) as executor:
            # Submit all scan tasks
            future_to_repo = {
                executor.submit(self._scan_repository, repo): repo
                for repo in repositories
            }

            # Process completed scans
            for future in as_completed(future_to_repo):
                repo = future_to_repo[future]

                try:
                    direct_deps, transitive_deps = future.result()
                    repo_dependencies[repo.full_name] = (direct_deps, transitive_deps)
                    logger.info(
                        f"Scanned {repo.full_name}: {len(direct_deps)} direct, {len(transitive_deps)} transitive"
                    )

                except Exception as e:
                    error = RepositoryError(
                        repository_full_name=repo.full_name,
                        error_type=self._classify_error(e),
                        error_message=str(e),
                        timestamp=datetime.now(),
                    )
                    failed_repositories.append(error)
                    logger.error(f"Failed to scan {repo.full_name}: {e}")

        # Aggregate results
        scan_result = self.aggregator.aggregate(
            repo_dependencies=repo_dependencies,
            organization=account,
            total_repositories=total_repositories,
            failed_repositories=failed_repositories,
        )

        logger.info(
            f"Scan complete: {scan_result.scanned_repositories}/{total_repositories} repositories scanned"
        )

        return scan_result

    def _scan_repository(
        self, repo
    ) -> Tuple[List[Dependency], List[Dependency]]:
        """Scan a single repository.

        Args:
            repo: Repository object

        Returns:
            Tuple of (direct_dependencies, transitive_dependencies)

        Raises:
            Exception: If scan fails
        """
        # Check rate limit before scanning
        rate_limit = self.rate_limiter.check_rate_limit()
        if self.rate_limiter.should_wait(rate_limit):
            logger.warning("Rate limit threshold reached, waiting...")
            self.rate_limiter.wait_for_rate_limit(rate_limit)

        # Fetch SBOM
        sbom_json = self.github_client.fetch_sbom(repo.owner, repo.name)

        # Parse SBOM
        direct_deps, transitive_deps = self.sbom_parser.parse_sbom(sbom_json)

        return direct_deps, transitive_deps

    def _classify_error(self, exception: Exception) -> str:
        """Classify exception into error type.

        Args:
            exception: Exception that occurred

        Returns:
            Error type string
        """
        error_message = str(exception).lower()

        if "403" in error_message or "permission" in error_message:
            return "permission_denied"
        elif "404" in error_message or "not found" in error_message:
            return "not_found"
        elif "503" in error_message or "timed out" in error_message:
            return "no_sbom"
        elif "rate limit" in error_message:
            return "rate_limit"
        elif "timeout" in error_message or "connection" in error_message:
            return "network_error"
        else:
            return "api_error"
