"""Data models for GitHub dependency scanning."""

from dataclasses import dataclass, field
from datetime import datetime
from typing import Dict, List, Optional, Set


@dataclass
class Repository:
    """Represents a GitHub repository within an organization."""

    owner: str
    name: str
    full_name: str
    is_archived: bool
    default_branch: str
    visibility: str
    has_dependency_graph: bool
    sbom_url: Optional[str] = None

    def __post_init__(self) -> None:
        """Validate repository data."""
        if self.full_name != f"{self.owner}/{self.name}":
            raise ValueError(
                f"full_name must match pattern '{{owner}}/{{name}}', got '{self.full_name}'"
            )


@dataclass
class License:
    """Represents open source license information for a dependency."""

    spdx_identifier: Optional[str] = None
    name: Optional[str] = None
    url: Optional[str] = None
    is_unknown: bool = False

    @property
    def display_name(self) -> str:
        """Get displayable license name."""
        if self.is_unknown:
            return "Unknown"
        if self.spdx_identifier == "NOASSERTION":
            return "Unknown"
        return self.spdx_identifier or self.name or "Unknown"


@dataclass
class Dependency:
    """Represents a software package dependency extracted from SBOM data."""

    name: str
    version: str
    ecosystem: str
    relationship_type: str  # "direct" or "transitive"
    license: Optional[License] = None
    purl: Optional[str] = None
    spdx_id: Optional[str] = None

    def __post_init__(self) -> None:
        """Validate dependency data."""
        if self.relationship_type not in ("direct", "transitive"):
            raise ValueError(
                f"relationship_type must be 'direct' or 'transitive', got '{self.relationship_type}'"
            )
        # Ensure ecosystem is lowercase
        self.ecosystem = self.ecosystem.lower()

    @property
    def dependency_key(self) -> str:
        """Generate unique identifier for this dependency.

        Uses ecosystem and name only (not version) to deduplicate packages
        that appear with different version strings across repositories.
        """
        return f"{self.ecosystem}:{self.name}"


@dataclass
class DependencyUsage:
    """Tracks which repositories use a specific dependency."""

    dependency: Dependency
    repositories: Set[str] = field(default_factory=set)

    @property
    def usage_count(self) -> int:
        """Get the number of repositories using this dependency."""
        return len(self.repositories)

    def add_repository(self, repo_full_name: str) -> None:
        """Add a repository to the usage tracking."""
        self.repositories.add(repo_full_name)


@dataclass
class RepositoryError:
    """Represents a repository that failed to scan."""

    repository_full_name: str
    error_type: str
    error_message: str
    timestamp: datetime


@dataclass
class ScanResult:
    """Represents the complete result of scanning an organization."""

    organization: str
    scan_timestamp: datetime
    total_repositories: int
    scanned_repositories: int
    failed_repositories: List[RepositoryError]
    direct_dependencies: Dict[str, DependencyUsage] = field(default_factory=dict)
    transitive_dependencies: Dict[str, DependencyUsage] = field(default_factory=dict)

    @property
    def unique_direct_count(self) -> int:
        """Count of unique direct dependencies."""
        return len(self.direct_dependencies)

    @property
    def unique_transitive_count(self) -> int:
        """Count of unique transitive dependencies."""
        return len(self.transitive_dependencies)

    @property
    def success_rate(self) -> float:
        """Calculate scan success rate as a percentage."""
        if self.total_repositories == 0:
            return 0.0
        return (self.scanned_repositories / self.total_repositories) * 100


@dataclass
class RateLimitStatus:
    """Tracks GitHub API rate limit consumption."""

    limit: int
    remaining: int
    reset_timestamp: datetime
    used: int

    @property
    def percentage_used(self) -> float:
        """Calculate percentage of rate limit used."""
        return (self.used / self.limit) * 100 if self.limit > 0 else 0.0

    @property
    def should_throttle(self) -> bool:
        """Determine if we should throttle requests (less than 10% remaining)."""
        return self.remaining < (self.limit * 0.1)
