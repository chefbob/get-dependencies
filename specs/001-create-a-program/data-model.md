# Data Model: Organization Dependency Inventory System

**Feature**: 001-create-a-program
**Date**: 2025-10-08
**Purpose**: Define core data structures for dependency scanning

## Overview

This document defines the data model for representing GitHub repositories, dependencies, licenses, and scan results. All entities are designed to be serializable for JSON caching and Excel export.

---

## Core Entities

### 1. Repository

Represents a GitHub repository within an organization.

**Attributes**:

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `owner` | `str` | Yes | Organization or user name |
| `name` | `str` | Yes | Repository name |
| `full_name` | `str` | Yes | Full name in format `owner/name` |
| `is_archived` | `bool` | Yes | Whether repository is archived |
| `default_branch` | `str` | Yes | Default branch name (usually `main` or `master`) |
| `visibility` | `str` | Yes | Repository visibility: `public`, `private`, or `internal` |
| `has_dependency_graph` | `bool` | Yes | Whether dependency graph is enabled |
| `sbom_url` | `str` | No | API URL for SBOM export |

**Validation Rules**:
- `full_name` must match pattern `{owner}/{name}`
- Active repositories have `is_archived = False`
- SBOM can only be fetched if `has_dependency_graph = True`

**State Transitions**:
- `pending` → `scanning` → `completed` or `failed`

**Python Model**:
```python
@dataclass
class Repository:
    owner: str
    name: str
    full_name: str
    is_archived: bool
    default_branch: str
    visibility: str
    has_dependency_graph: bool
    sbom_url: Optional[str] = None
```

---

### 2. Dependency

Represents a software package dependency extracted from SBOM data.

**Attributes**:

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `name` | `str` | Yes | Package name (e.g., `requests`, `react`) |
| `version` | `str` | Yes | Version string (e.g., `2.31.0`, `18.2.0`) |
| `ecosystem` | `str` | Yes | Package ecosystem (e.g., `npm`, `pip`, `maven`) |
| `license` | `Optional[License]` | No | License information |
| `purl` | `str` | No | Package URL (PURL) identifier |
| `spdx_id` | `str` | No | SPDX identifier from SBOM |
| `relationship_type` | `str` | Yes | `direct` or `transitive` |

**Validation Rules**:
- `name` and `version` together form a unique identifier per ecosystem
- `ecosystem` must be lowercase (e.g., `npm` not `NPM`)
- `relationship_type` must be either `direct` or `transitive`

**Derived Properties**:
- `dependency_key`: Unique identifier = `f"{ecosystem}:{name}@{version}"`

**Python Model**:
```python
@dataclass
class Dependency:
    name: str
    version: str
    ecosystem: str
    relationship_type: str  # "direct" or "transitive"
    license: Optional['License'] = None
    purl: Optional[str] = None
    spdx_id: Optional[str] = None

    @property
    def dependency_key(self) -> str:
        return f"{self.ecosystem}:{self.name}@{self.version}"
```

---

### 3. License

Represents open source license information for a dependency.

**Attributes**:

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `spdx_identifier` | `Optional[str]` | No | SPDX license ID (e.g., `MIT`, `Apache-2.0`) |
| `name` | `Optional[str]` | No | License name if SPDX ID not available |
| `url` | `Optional[str]` | No | URL to license text |
| `is_unknown` | `bool` | Yes | True if license could not be determined |

**Validation Rules**:
- If `is_unknown = True`, other fields may be `None`
- If `is_unknown = False`, at least one of `spdx_identifier` or `name` should be present

**Special Cases**:
- `NOASSERTION`: Treated as unknown license
- Multiple licenses: Stored as string with separator (e.g., `MIT OR Apache-2.0`)

**Python Model**:
```python
@dataclass
class License:
    spdx_identifier: Optional[str] = None
    name: Optional[str] = None
    url: Optional[str] = None
    is_unknown: bool = False

    @property
    def display_name(self) -> str:
        if self.is_unknown:
            return "Unknown"
        return self.spdx_identifier or self.name or "Unknown"
```

---

### 4. DependencyUsage

Tracks which repositories use a specific dependency.

**Attributes**:

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `dependency` | `Dependency` | Yes | The dependency being used |
| `repositories` | `Set[str]` | Yes | Set of repository full names using this dependency |
| `usage_count` | `int` | Yes | Number of repositories using this dependency |

**Derived Properties**:
- `usage_count` = `len(repositories)`

**Python Model**:
```python
@dataclass
class DependencyUsage:
    dependency: Dependency
    repositories: Set[str] = field(default_factory=set)

    @property
    def usage_count(self) -> int:
        return len(self.repositories)

    def add_repository(self, repo_full_name: str) -> None:
        self.repositories.add(repo_full_name)
```

---

### 5. ScanResult

Represents the complete result of scanning an organization.

**Attributes**:

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `organization` | `str` | Yes | Organization name |
| `scan_timestamp` | `datetime` | Yes | When scan was performed |
| `total_repositories` | `int` | Yes | Total repos in organization |
| `scanned_repositories` | `int` | Yes | Number of repos successfully scanned |
| `failed_repositories` | `List[RepositoryError]` | Yes | Repos that failed to scan |
| `direct_dependencies` | `Dict[str, DependencyUsage]` | Yes | Map of dependency_key → DependencyUsage for direct deps |
| `transitive_dependencies` | `Dict[str, DependencyUsage]` | Yes | Map of dependency_key → DependencyUsage for transitive deps |
| `unique_direct_count` | `int` | Yes | Count of unique direct dependencies |
| `unique_transitive_count` | `int` | Yes | Count of unique transitive dependencies |

**Validation Rules**:
- `scanned_repositories + len(failed_repositories) ≤ total_repositories`
- `unique_direct_count = len(direct_dependencies)`
- `unique_transitive_count = len(transitive_dependencies)`

**Python Model**:
```python
@dataclass
class ScanResult:
    organization: str
    scan_timestamp: datetime
    total_repositories: int
    scanned_repositories: int
    failed_repositories: List['RepositoryError']
    direct_dependencies: Dict[str, DependencyUsage] = field(default_factory=dict)
    transitive_dependencies: Dict[str, DependencyUsage] = field(default_factory=dict)

    @property
    def unique_direct_count(self) -> int:
        return len(self.direct_dependencies)

    @property
    def unique_transitive_count(self) -> int:
        return len(self.transitive_dependencies)

    @property
    def success_rate(self) -> float:
        if self.total_repositories == 0:
            return 0.0
        return (self.scanned_repositories / self.total_repositories) * 100
```

---

### 6. RepositoryError

Represents a repository that failed to scan.

**Attributes**:

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `repository_full_name` | `str` | Yes | Repository that failed |
| `error_type` | `str` | Yes | Error category (e.g., `permission_denied`, `api_error`, `no_sbom`) |
| `error_message` | `str` | Yes | Detailed error message |
| `timestamp` | `datetime` | Yes | When error occurred |

**Error Types**:
- `permission_denied`: No access to repository
- `api_error`: GitHub API returned error
- `no_sbom`: Dependency graph not enabled
- `rate_limit`: Hit rate limit (should not happen with proper throttling)
- `network_error`: Network connectivity issue
- `parse_error`: SBOM parsing failed

**Python Model**:
```python
@dataclass
class RepositoryError:
    repository_full_name: str
    error_type: str
    error_message: str
    timestamp: datetime
```

---

### 7. RateLimitStatus

Tracks GitHub API rate limit consumption.

**Attributes**:

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `limit` | `int` | Yes | Maximum requests per hour |
| `remaining` | `int` | Yes | Requests remaining |
| `reset_timestamp` | `datetime` | Yes | When limit resets |
| `used` | `int` | Yes | Requests used |

**Validation Rules**:
- `used + remaining = limit`
- `reset_timestamp` must be in the future

**Python Model**:
```python
@dataclass
class RateLimitStatus:
    limit: int
    remaining: int
    reset_timestamp: datetime
    used: int

    @property
    def percentage_used(self) -> float:
        return (self.used / self.limit) * 100 if self.limit > 0 else 0.0

    @property
    def should_throttle(self) -> bool:
        # Throttle if less than 10% remaining
        return self.remaining < (self.limit * 0.1)
```

---

## Relationships

```
Organization
    ↓ has many
Repository
    ↓ contains (via SBOM)
Dependency
    ↓ has one
License

ScanResult
    ↓ aggregates
DependencyUsage
    ↓ references
Dependency + Set[Repository]
```

---

## Data Flow

```
1. Fetch Repositories
   Organization → List[Repository]

2. Fetch SBOM per Repository
   Repository → SBOM JSON

3. Parse SBOM
   SBOM JSON → List[Dependency]

4. Aggregate Dependencies
   List[Dependency] × Repository → DependencyUsage

5. Build ScanResult
   All DependencyUsage → ScanResult

6. Export to Excel
   ScanResult → Excel file (.xlsx)
```

---

## JSON Serialization

All data models support JSON serialization for caching and debugging:

```python
# Example serialization
from dataclasses import asdict
import json

scan_result = ScanResult(...)
json_data = asdict(scan_result)
with open("scan_result.json", "w") as f:
    json.dump(json_data, f, indent=2, default=str)
```

---

## Excel Export Schema

### Sheet 1: Direct Dependencies

| Column | Type | Source |
|--------|------|--------|
| Package Name | str | `Dependency.name` |
| Version | str | `Dependency.version` |
| Ecosystem | str | `Dependency.ecosystem` |
| License | str | `License.display_name` |
| Used By (Count) | int | `DependencyUsage.usage_count` |
| Repositories | str | `", ".join(DependencyUsage.repositories)` |

### Sheet 2: Transitive Dependencies

Same schema as Direct Dependencies sheet.

### Sheet 3: Scan Summary

| Field | Value |
|-------|-------|
| Organization | `ScanResult.organization` |
| Scan Date | `ScanResult.scan_timestamp` |
| Total Repositories | `ScanResult.total_repositories` |
| Successfully Scanned | `ScanResult.scanned_repositories` |
| Failed | `len(ScanResult.failed_repositories)` |
| Unique Direct Dependencies | `ScanResult.unique_direct_count` |
| Unique Transitive Dependencies | `ScanResult.unique_transitive_count` |
| Success Rate | `ScanResult.success_rate%` |

### Sheet 4: Errors (if any)

| Column | Type | Source |
|--------|------|--------|
| Repository | str | `RepositoryError.repository_full_name` |
| Error Type | str | `RepositoryError.error_type` |
| Error Message | str | `RepositoryError.error_message` |
| Timestamp | str | `RepositoryError.timestamp` |

---

## Notes

- All datetime fields use ISO 8601 format for serialization
- Dependency keys are case-sensitive
- Repository full names use format `owner/repo-name`
- Empty license fields are displayed as "Unknown" in Excel
- All sets are converted to sorted lists for JSON serialization
