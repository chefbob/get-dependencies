# GitHub API Contracts

**Feature**: 001-create-a-program
**Date**: 2025-10-08
**Purpose**: Document expected GitHub API request/response formats

## Overview

This document defines the contracts for GitHub REST API endpoints used by the dependency scanning tool.

---

## 1. List Organization Repositories

### Endpoint

```
GET /orgs/{org}/repos
```

### Authentication

- Requires: GitHub App installation token, PAT, or OAuth token
- Scopes needed: `repo` (read access)

### Request Parameters

| Parameter | Type | Required | Description |
|-----------|------|----------|-------------|
| `org` | path | Yes | Organization name |
| `type` | query | No | Filter by type: `all`, `public`, `private`, `forks`, `sources`, `member` (default: `all`) |
| `sort` | query | No | Sort by: `created`, `updated`, `pushed`, `full_name` (default: `created`) |
| `per_page` | query | No | Results per page (max 100, default 30) |
| `page` | query | No | Page number for pagination |

### Response Format

**Status**: 200 OK

```json
[
  {
    "id": 123456,
    "name": "example-repo",
    "full_name": "my-org/example-repo",
    "owner": {
      "login": "my-org",
      "type": "Organization"
    },
    "private": false,
    "archived": false,
    "disabled": false,
    "visibility": "public",
    "default_branch": "main",
    "has_issues": true,
    "has_projects": true,
    "has_downloads": true
  }
]
```

### Pagination

- Link header contains pagination URLs
- Example: `Link: <https://api.github.com/orgs/my-org/repos?page=2>; rel="next"`

### Error Responses

| Status | Error | Meaning |
|--------|-------|---------|
| 401 | Unauthorized | Invalid or missing authentication |
| 404 | Not Found | Organization does not exist or no access |
| 403 | Forbidden | Rate limit exceeded or insufficient permissions |

---

## 2. Export Repository SBOM

### Endpoint

```
GET /repos/{owner}/{repo}/dependency-graph/sbom
```

### Authentication

- Requires: GitHub App installation token, PAT, or OAuth token
- Scopes needed: `repo` (read access) or `security_events` (read)

### Request Parameters

| Parameter | Type | Required | Description |
|-----------|------|----------|-------------|
| `owner` | path | Yes | Repository owner (org or user) |
| `repo` | path | Yes | Repository name |

### Request Headers

```
Accept: application/vnd.github+json
Authorization: Bearer {token}
X-GitHub-Api-Version: 2022-11-28
```

### Response Format

**Status**: 200 OK

```json
{
  "SPDXID": "SPDXRef-DOCUMENT",
  "spdxVersion": "SPDX-2.3",
  "creationInfo": {
    "created": "2025-10-08T12:00:00Z",
    "creators": ["Tool: GitHub.com-Dependency-Graph"]
  },
  "name": "my-org/example-repo",
  "dataLicense": "CC0-1.0",
  "documentDescribes": ["SPDXRef-my-org-example-repo"],
  "documentNamespace": "https://github.com/my-org/example-repo/dependency_graph/sbom-abc123",

  "packages": [
    {
      "SPDXID": "SPDXRef-Package-requests",
      "name": "requests",
      "versionInfo": "2.31.0",
      "downloadLocation": "NOASSERTION",
      "filesAnalyzed": false,
      "licenseConcluded": "Apache-2.0",
      "licenseDeclared": "Apache-2.0",
      "externalRefs": [
        {
          "referenceCategory": "PACKAGE-MANAGER",
          "referenceType": "purl",
          "referenceLocator": "pkg:pypi/requests@2.31.0"
        }
      ]
    }
  ],

  "relationships": [
    {
      "spdxElementId": "SPDXRef-my-org-example-repo",
      "relationshipType": "DEPENDS_ON",
      "relatedSpdxElement": "SPDXRef-Package-requests"
    },
    {
      "spdxElementId": "SPDXRef-Package-requests",
      "relationshipType": "DEPENDS_ON",
      "relatedSpdxElement": "SPDXRef-Package-urllib3"
    }
  ]
}
```

### SPDX Package Fields

| Field | Type | Description |
|-------|------|-------------|
| `SPDXID` | string | Unique SPDX identifier |
| `name` | string | Package name |
| `versionInfo` | string | Package version |
| `licenseConcluded` | string | SPDX license ID or `NOASSERTION` |
| `licenseDeclared` | string | License declared by package |
| `externalRefs` | array | External references (PURL, etc.) |

### SPDX Relationship Types

| Type | Meaning |
|------|---------|
| `DEPENDS_ON` | Element depends on another element |
| `DEPENDENCY_OF` | Inverse of DEPENDS_ON |

### Determining Direct vs Transitive

**Direct Dependencies**:
- Relationships where `spdxElementId` is the document root (e.g., `SPDXRef-my-org-example-repo`)
- These are top-level dependencies

**Transitive Dependencies**:
- Relationships where `spdxElementId` is another package (not the root)
- These are dependencies of dependencies

### Error Responses

| Status | Error | Meaning |
|--------|-------|---------|
| 401 | Unauthorized | Invalid or missing authentication |
| 403 | Forbidden | Dependency graph not enabled or insufficient permissions |
| 404 | Not Found | Repository does not exist |
| 503 | Service Unavailable | SBOM generation in progress, retry later |

---

## 3. Check Rate Limit Status

### Endpoint

```
GET /rate_limit
```

### Authentication

- Requires: Any valid token
- No special scopes needed

### Response Format

**Status**: 200 OK

```json
{
  "resources": {
    "core": {
      "limit": 15000,
      "remaining": 14500,
      "reset": 1696776000,
      "used": 500
    },
    "graphql": {
      "limit": 5000,
      "remaining": 5000,
      "reset": 1696776000,
      "used": 0
    }
  },
  "rate": {
    "limit": 15000,
    "remaining": 14500,
    "reset": 1696776000,
    "used": 500
  }
}
```

### Rate Limit Response Fields

| Field | Type | Description |
|-------|------|-------------|
| `limit` | integer | Maximum requests per hour |
| `remaining` | integer | Requests remaining in current window |
| `reset` | integer | Unix timestamp when limit resets |
| `used` | integer | Requests used in current window |

### Rate Limit by Authentication Type

| Auth Type | Core API Limit | Notes |
|-----------|----------------|-------|
| GitHub App (org) | 15,000/hour | Scales with organization size |
| PAT / OAuth | 5,000/hour | Per user |
| GITHUB_TOKEN | 1,000/hour/repo | Per repository in Actions |
| Unauthenticated | 60/hour | Very limited |

---

## Response Headers

All GitHub API responses include rate limit headers:

```
x-ratelimit-limit: 15000
x-ratelimit-remaining: 14500
x-ratelimit-reset: 1696776000
x-ratelimit-used: 500
x-ratelimit-resource: core
```

---

## Error Handling

### Standard Error Response

```json
{
  "message": "Not Found",
  "documentation_url": "https://docs.github.com/rest/...",
  "status": "404"
}
```

### Rate Limit Error

```json
{
  "message": "API rate limit exceeded for user ID 12345.",
  "documentation_url": "https://docs.github.com/rest/overview/resources-in-the-rest-api#rate-limiting"
}
```

Response includes:
```
Status: 403 Forbidden
Retry-After: 120
x-ratelimit-remaining: 0
```

---

## Implementation Notes

### Pagination Strategy

```python
def get_all_repositories(org: str) -> List[Repository]:
    repos = []
    page = 1
    per_page = 100  # Maximum

    while True:
        response = github_get(f"/orgs/{org}/repos", params={
            "type": "all",
            "per_page": per_page,
            "page": page
        })

        batch = response.json()
        if not batch:
            break

        repos.extend(batch)
        page += 1

        # Check Link header for next page
        if 'next' not in response.links:
            break

    return repos
```

### Rate Limit Handling

```python
def check_rate_limit() -> RateLimitStatus:
    response = github_get("/rate_limit")
    data = response.json()

    core = data["resources"]["core"]
    return RateLimitStatus(
        limit=core["limit"],
        remaining=core["remaining"],
        reset_timestamp=datetime.fromtimestamp(core["reset"]),
        used=core["used"]
    )

def should_throttle(status: RateLimitStatus) -> bool:
    # Throttle if less than 10% remaining
    return status.remaining < (status.limit * 0.1)
```

### SBOM Parsing Strategy

Using manual JSON parsing with standard library:

```python
from typing import List, Tuple, Optional
import json

def parse_sbom(sbom_json: dict) -> Tuple[List[Dependency], List[Dependency]]:
    """Parse SBOM using manual JSON parsing."""

    # Build package lookup from SBOM packages
    packages = {}
    for pkg in sbom_json.get("packages", []):
        dep = convert_package_to_dependency(pkg)
        packages[pkg["SPDXID"]] = dep

    # Get root element (the repository itself)
    root_id = sbom_json.get("documentDescribes", [None])[0]
    if not root_id:
        # Fallback: use document SPDXID
        root_id = sbom_json.get("SPDXID")

    direct_deps = []
    transitive_deps = []

    # Process relationships to determine direct vs transitive
    for rel in sbom_json.get("relationships", []):
        if rel.get("relationshipType") != "DEPENDS_ON":
            continue

        dep = packages.get(rel.get("relatedSpdxElement"))
        if not dep:
            continue

        # Direct dependency: repository depends directly on it
        if rel.get("spdxElementId") == root_id:
            dep.relationship_type = "direct"
            direct_deps.append(dep)
        else:
            # Transitive: another package depends on it
            dep.relationship_type = "transitive"
            transitive_deps.append(dep)

    return direct_deps, transitive_deps


def convert_package_to_dependency(pkg: dict) -> Dependency:
    """Convert SPDX package dict to our Dependency model."""

    # Extract ecosystem and PURL from external references
    ecosystem = "unknown"
    purl = None

    for ref in pkg.get("externalRefs", []):
        if ref.get("referenceType") == "purl":
            purl = ref.get("referenceLocator")
            if purl:
                # Parse pkg:pypi/requests@2.31.0 -> "pypi"
                try:
                    ecosystem = purl.split(":")[1].split("/")[0]
                except (IndexError, AttributeError):
                    ecosystem = "unknown"
            break

    # Extract license information
    license_concluded = pkg.get("licenseConcluded")
    license_declared = pkg.get("licenseDeclared")

    # Handle NOASSERTION and NONE
    if license_concluded in ("NOASSERTION", "NONE"):
        license_concluded = None
    if license_declared in ("NOASSERTION", "NONE"):
        license_declared = None

    return Dependency(
        name=pkg.get("name", "unknown"),
        version=pkg.get("versionInfo", "unknown"),
        ecosystem=ecosystem,
        license=License(
            spdx_identifier=license_concluded,
            name=license_declared,
            is_unknown=(license_concluded is None and license_declared is None)
        ),
        purl=purl,
        spdx_id=pkg.get("SPDXID"),
        relationship_type="unknown"  # Will be set by relationship parsing
    )
```

---

## Testing Contracts

### Mock SBOM Response

See `/tests/fixtures/sample_sbom.json` for a complete example SBOM response.

### Mock Scenarios

1. **Successful SBOM fetch**: 200 OK with complete SPDX data
2. **Dependency graph disabled**: 403 Forbidden
3. **Repository not found**: 404 Not Found
4. **Rate limit exceeded**: 403 Forbidden with rate limit message
5. **SBOM still generating**: 503 Service Unavailable

---

## References

- [GitHub REST API Documentation](https://docs.github.com/en/rest)
- [SBOM Export Endpoint](https://docs.github.com/en/rest/dependency-graph/sboms)
- [SPDX 2.3 Specification](https://spdx.github.io/spdx-spec/v2.3/)
- [Rate Limiting](https://docs.github.com/en/rest/using-the-rest-api/rate-limits-for-the-rest-api)
