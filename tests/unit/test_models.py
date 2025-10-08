"""Unit tests for data models."""

from datetime import datetime

import pytest

from get_dependencies.models import (
    Dependency,
    DependencyUsage,
    License,
    RateLimitStatus,
    Repository,
    RepositoryError,
    ScanResult,
)


class TestRepository:
    """Tests for Repository model."""

    def test_repository_creation(self) -> None:
        """Test creating a valid repository."""
        repo = Repository(
            owner="test-org",
            name="test-repo",
            full_name="test-org/test-repo",
            is_archived=False,
            default_branch="main",
            visibility="public",
            has_dependency_graph=True,
        )
        assert repo.owner == "test-org"
        assert repo.name == "test-repo"
        assert repo.full_name == "test-org/test-repo"

    def test_repository_invalid_full_name(self) -> None:
        """Test that invalid full_name raises ValueError."""
        with pytest.raises(ValueError, match="full_name must match pattern"):
            Repository(
                owner="test-org",
                name="test-repo",
                full_name="wrong-name",
                is_archived=False,
                default_branch="main",
                visibility="public",
                has_dependency_graph=True,
            )


class TestLicense:
    """Tests for License model."""

    def test_license_with_spdx(self) -> None:
        """Test license with SPDX identifier."""
        license_obj = License(spdx_identifier="MIT")
        assert license_obj.display_name == "MIT"

    def test_license_noassertion(self) -> None:
        """Test NOASSERTION is treated as unknown."""
        license_obj = License(spdx_identifier="NOASSERTION")
        assert license_obj.display_name == "Unknown"

    def test_license_unknown(self) -> None:
        """Test unknown license flag."""
        license_obj = License(is_unknown=True)
        assert license_obj.display_name == "Unknown"

    def test_license_with_name_only(self) -> None:
        """Test license with name but no SPDX."""
        license_obj = License(name="Custom License")
        assert license_obj.display_name == "Custom License"

    def test_license_empty(self) -> None:
        """Test empty license defaults to Unknown."""
        license_obj = License()
        assert license_obj.display_name == "Unknown"


class TestDependency:
    """Tests for Dependency model."""

    def test_dependency_creation(self) -> None:
        """Test creating a valid dependency."""
        dep = Dependency(
            name="requests",
            version="2.31.0",
            ecosystem="pip",
            relationship_type="direct",
        )
        assert dep.name == "requests"
        assert dep.ecosystem == "pip"

    def test_dependency_key_generation(self) -> None:
        """Test dependency key is correctly formatted."""
        dep = Dependency(
            name="react",
            version="18.2.0",
            ecosystem="npm",
            relationship_type="transitive",
        )
        assert dep.dependency_key == "npm:react@18.2.0"

    def test_dependency_ecosystem_lowercase(self) -> None:
        """Test ecosystem is converted to lowercase."""
        dep = Dependency(
            name="test",
            version="1.0.0",
            ecosystem="NPM",
            relationship_type="direct",
        )
        assert dep.ecosystem == "npm"

    def test_dependency_invalid_relationship_type(self) -> None:
        """Test that invalid relationship type raises ValueError."""
        with pytest.raises(ValueError, match="relationship_type must be"):
            Dependency(
                name="test",
                version="1.0.0",
                ecosystem="npm",
                relationship_type="invalid",
            )


class TestDependencyUsage:
    """Tests for DependencyUsage model."""

    def test_dependency_usage_creation(self) -> None:
        """Test creating a dependency usage tracker."""
        dep = Dependency(
            name="lodash",
            version="4.17.21",
            ecosystem="npm",
            relationship_type="direct",
        )
        usage = DependencyUsage(dependency=dep)
        assert usage.usage_count == 0

    def test_add_repository(self) -> None:
        """Test adding repositories to usage tracker."""
        dep = Dependency(
            name="lodash",
            version="4.17.21",
            ecosystem="npm",
            relationship_type="direct",
        )
        usage = DependencyUsage(dependency=dep)
        usage.add_repository("org/repo1")
        usage.add_repository("org/repo2")
        assert usage.usage_count == 2
        assert "org/repo1" in usage.repositories
        assert "org/repo2" in usage.repositories

    def test_add_duplicate_repository(self) -> None:
        """Test that adding duplicate repository doesn't increase count."""
        dep = Dependency(
            name="lodash",
            version="4.17.21",
            ecosystem="npm",
            relationship_type="direct",
        )
        usage = DependencyUsage(dependency=dep)
        usage.add_repository("org/repo1")
        usage.add_repository("org/repo1")
        assert usage.usage_count == 1


class TestRepositoryError:
    """Tests for RepositoryError model."""

    def test_repository_error_creation(self) -> None:
        """Test creating a repository error."""
        error = RepositoryError(
            repository_full_name="org/repo",
            error_type="permission_denied",
            error_message="Access denied",
            timestamp=datetime.now(),
        )
        assert error.repository_full_name == "org/repo"
        assert error.error_type == "permission_denied"


class TestScanResult:
    """Tests for ScanResult model."""

    def test_scan_result_creation(self) -> None:
        """Test creating a scan result."""
        result = ScanResult(
            organization="test-org",
            scan_timestamp=datetime.now(),
            total_repositories=10,
            scanned_repositories=8,
            failed_repositories=[],
        )
        assert result.organization == "test-org"
        assert result.total_repositories == 10

    def test_success_rate_calculation(self) -> None:
        """Test success rate calculation."""
        result = ScanResult(
            organization="test-org",
            scan_timestamp=datetime.now(),
            total_repositories=10,
            scanned_repositories=8,
            failed_repositories=[],
        )
        assert result.success_rate == 80.0

    def test_success_rate_zero_repos(self) -> None:
        """Test success rate with zero repositories."""
        result = ScanResult(
            organization="test-org",
            scan_timestamp=datetime.now(),
            total_repositories=0,
            scanned_repositories=0,
            failed_repositories=[],
        )
        assert result.success_rate == 0.0

    def test_unique_counts(self) -> None:
        """Test unique dependency counts."""
        dep1 = Dependency("pkg1", "1.0.0", "npm", "direct")
        dep2 = Dependency("pkg2", "2.0.0", "npm", "transitive")

        result = ScanResult(
            organization="test-org",
            scan_timestamp=datetime.now(),
            total_repositories=5,
            scanned_repositories=5,
            failed_repositories=[],
            direct_dependencies={"npm:pkg1@1.0.0": DependencyUsage(dep1)},
            transitive_dependencies={"npm:pkg2@2.0.0": DependencyUsage(dep2)},
        )

        assert result.unique_direct_count == 1
        assert result.unique_transitive_count == 1


class TestRateLimitStatus:
    """Tests for RateLimitStatus model."""

    def test_rate_limit_creation(self) -> None:
        """Test creating rate limit status."""
        rate_limit = RateLimitStatus(
            limit=5000,
            remaining=4000,
            reset_timestamp=datetime.now(),
            used=1000,
        )
        assert rate_limit.limit == 5000
        assert rate_limit.remaining == 4000

    def test_percentage_used_calculation(self) -> None:
        """Test percentage used calculation."""
        rate_limit = RateLimitStatus(
            limit=5000,
            remaining=2500,
            reset_timestamp=datetime.now(),
            used=2500,
        )
        assert rate_limit.percentage_used == 50.0

    def test_should_throttle_low_remaining(self) -> None:
        """Test throttle when less than 10% remaining."""
        rate_limit = RateLimitStatus(
            limit=5000,
            remaining=400,  # 8% remaining
            reset_timestamp=datetime.now(),
            used=4600,
        )
        assert rate_limit.should_throttle is True

    def test_should_not_throttle_sufficient_remaining(self) -> None:
        """Test no throttle when more than 10% remaining."""
        rate_limit = RateLimitStatus(
            limit=5000,
            remaining=1000,  # 20% remaining
            reset_timestamp=datetime.now(),
            used=4000,
        )
        assert rate_limit.should_throttle is False

    def test_percentage_used_zero_limit(self) -> None:
        """Test percentage calculation with zero limit."""
        rate_limit = RateLimitStatus(
            limit=0,
            remaining=0,
            reset_timestamp=datetime.now(),
            used=0,
        )
        assert rate_limit.percentage_used == 0.0
