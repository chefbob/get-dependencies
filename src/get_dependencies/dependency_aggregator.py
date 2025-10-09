"""Dependency aggregation and deduplication logic."""

import logging
from datetime import datetime
from typing import Dict, List, Tuple

from get_dependencies.models import Dependency, DependencyUsage, RepositoryError, ScanResult

logger = logging.getLogger(__name__)


class DependencyAggregator:
    """Aggregate and deduplicate dependencies across repositories."""

    def aggregate(
        self,
        repo_dependencies: Dict[str, Tuple[List[Dependency], List[Dependency]]],
        organization: str,
        total_repositories: int,
        failed_repositories: List[RepositoryError],
    ) -> ScanResult:
        """Aggregate dependencies from multiple repositories.

        Args:
            repo_dependencies: Map of repo_full_name -> (direct_deps, transitive_deps)
            organization: Organization name
            total_repositories: Total number of repositories scanned
            failed_repositories: List of repositories that failed to scan

        Returns:
            ScanResult with aggregated dependencies
        """
        logger.info(f"Aggregating dependencies from {len(repo_dependencies)} repositories")

        # Track unique dependencies
        direct_usage: Dict[str, DependencyUsage] = {}
        transitive_usage: Dict[str, DependencyUsage] = {}

        # Process each repository's dependencies
        for repo_full_name, (direct_deps, transitive_deps) in repo_dependencies.items():
            # Aggregate direct dependencies
            for dep in direct_deps:
                key = dep.dependency_key
                if key not in direct_usage:
                    direct_usage[key] = DependencyUsage(dependency=dep)
                direct_usage[key].add_repository(repo_full_name)

            # Aggregate transitive dependencies
            for dep in transitive_deps:
                key = dep.dependency_key
                if key not in transitive_usage:
                    transitive_usage[key] = DependencyUsage(dependency=dep)
                transitive_usage[key].add_repository(repo_full_name)

        scan_result = ScanResult(
            organization=organization,
            scan_timestamp=datetime.now(),
            total_repositories=total_repositories,
            scanned_repositories=len(repo_dependencies),
            failed_repositories=failed_repositories,
            direct_dependencies=direct_usage,
            transitive_dependencies=transitive_usage,
        )

        logger.info(
            f"Aggregation complete: {scan_result.unique_direct_count} unique direct, "
            f"{scan_result.unique_transitive_count} unique transitive dependencies"
        )

        return scan_result
