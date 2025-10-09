# Research Findings: Organization Dependency Inventory System

**Date**: 2025-10-08
**Feature**: 001-create-a-program
**Purpose**: Resolve technical unknowns from planning phase

## Overview

This document captures research findings for key technical decisions needed to implement the dependency scanning tool.

---

## Research Area 1: Authentication Strategy

### Decision: Use GitHub App Installation Tokens

### Rationale

**GitHub App installation tokens are the recommended approach** for automated organizational workflows for several key reasons:

1. **Superior Rate Limits**: 15,000 requests/hour (vs 5,000 for OAuth/PAT, 1,000 for GITHUB_TOKEN per repo)
2. **Security**: Short-lived tokens (1 hour expiration) reduce risk if compromised
3. **Fine-Grained Permissions**: More granular than OAuth scopes
4. **Scalability**: Rate limits scale with organization size
5. **No Manual Token Management**: Tokens generated programmatically in workflows

### Alternatives Considered

| Authentication Method | Rate Limit | Expiration | Best Use Case | Why Not Chosen |
|----------------------|------------|------------|---------------|----------------|
| **GITHUB_TOKEN** (Actions built-in) | 1,000/hour per repo | Workflow duration | Single-repo operations | Too limited for org-wide scanning |
| **OAuth App Token** | 5,000/hour | Manual refresh needed | User-facing apps | Requires user authorization flow |
| **Personal Access Token (PAT)** | 5,000/hour | 90 days (fine-grained) | Personal automation | Manual rotation, security risk |
| **GitHub App** ✅ | 15,000/hour | 1 hour (auto-refresh) | Org automation | **SELECTED** |

### Implementation Approach

For GitHub Actions workflow:
- Use `actions/create-github-app-token@v1` action to generate installation token
- Store GitHub App ID and private key as repository secrets
- Token automatically refreshes and provides org-wide access

For local CLI execution:
- Support both GitHub App authentication and PAT as fallback
- Document GitHub App setup process in README

### References

- [GitHub Docs: Deciding when to build a GitHub App](https://docs.github.com/en/apps/creating-github-apps/about-creating-github-apps/deciding-when-to-build-a-github-app)
- [GitHub Actions: GitHub App Token Marketplace](https://github.com/marketplace/actions/github-app-token)

---

## Research Area 2: API Strategy (SBOM vs GraphQL)

### Decision: Use SBOM Export REST API

### Rationale

**The SBOM Export API is more efficient for bulk organizational scanning:**

1. **Simpler Integration**: Single REST call per repository vs complex GraphQL queries
2. **Complete Data**: Returns dependencies, versions, and licenses in one response
3. **Standard Format**: SPDX 2.3 JSON with excellent library support
4. **Rate Limit Efficiency**: One API call per repo (1000 repos = 1000 calls, well within 15k/hour limit)
5. **Direct/Transitive Support**: SPDX relationships include DEPENDS_ON with dependency tree
6. **Proven Approach**: Recommended by GitHub community over GraphQL for this use case

### Alternatives Considered

| Approach | Pros | Cons | Verdict |
|----------|------|------|---------|
| **SBOM REST API** ✅ | • Simple REST calls<br>• Standard SPDX format<br>• 1 call per repo<br>• Complete data | • Requires SPDX parsing<br>• Direct/transitive distinction needs relationship parsing | **SELECTED** |
| **GraphQL API** | • Explicit `relationship` field<br>• Can batch queries<br>• Flexible field selection | • Complex query construction<br>• Pagination needed<br>• Less efficient for bulk scans<br>• Non-standard format | Not ideal for bulk scanning |

### Technical Details

**Endpoint**: `GET /repos/{owner}/{repo}/dependency-graph/sbom`

**Response Format**: SPDX 2.3 JSON containing:
- `packages[]`: Array of dependencies with name, version, license
- `relationships[]`: DEPENDS_ON entries showing dependency tree
- Direct dependencies: Top-level DEPENDS_ON from document root
- Transitive dependencies: Nested DEPENDS_ON from other packages

**Rate Limit Consumption**: For 1000 repositories = 1000 API calls ≈ 4 minutes at full speed (or 13 minutes with conservative pacing)

### Implementation Approach

1. Fetch SBOM JSON for each repository via REST API
2. Parse SPDX format to extract packages and relationships
3. Traverse relationship tree to distinguish direct vs transitive
4. Extract license info from package `licenseConcluded` or `licenseDeclared` fields

### References

- [Prefer using GitHub SBOM API over GraphQL](https://www.jvt.me/posts/2023/09/10/github-dependency-api-sbom/)
- [GitHub Changelog: SBOM with REST API](https://github.blog/changelog/2023-04-12-generate-an-sbom-with-the-rest-api/)
- [SPDX Specification: Relationships](https://spdx.github.io/spdx-spec/v2.3/relationships-between-SPDX-elements/)

---

## Research Area 3: Python Library Selection

### Decision Summary

| Category | Selected Library | Rationale |
|----------|------------------|-----------|
| **GitHub API Client** | `requests` + manual REST calls | SBOM endpoint is simple REST; no need for heavy wrapper |
| **SPDX Parsing** | Manual JSON parsing | SPDX structure is straightforward; avoid heavyweight dependencies |
| **Excel Generation** | `openpyxl` | Best for creating multi-sheet Excel files with formatting |

### 3.1 GitHub API Client

**Decision**: Use `requests` with manual REST API calls

**Rationale**:
- SBOM API is a simple REST endpoint requiring only: `GET /repos/{owner}/{repo}/dependency-graph/sbom`
- No need for complex library abstractions (PyGithub, ghapi) that add dependencies
- Direct control over authentication, headers, and rate limiting
- Easier to mock and test
- Smaller dependency footprint

**Alternatives Considered**:

| Library | Pros | Cons | Verdict |
|---------|------|------|---------|
| **requests** ✅ | • Lightweight<br>• Full control<br>• Easy testing | • Manual API handling | **SELECTED** |
| **PyGithub** | • Mature library<br>• High-level abstractions | • Doesn't support SBOM endpoint well<br>• Heavyweight<br>• Extra complexity | Overkill for our needs |
| **ghapi** | • Modern design<br>• Auto-pagination<br>• Full API coverage | • Additional learning curve<br>• Not needed for simple REST | Unnecessary abstraction |

### 3.2 SPDX Parsing

**Decision**: Manual JSON parsing (standard library `json` module)

**Rationale**:
- **Zero dependencies**: Uses only Python standard library
- **Simple use case**: We're only reading well-formed GitHub SBOMs, not writing or validating
- **Full control**: Easy to debug, customize, and understand
- **Lightweight**: No external packages to maintain or update
- **Sufficient**: GitHub's SBOM output is consistent and predictable
- **~50 lines of code**: Straightforward dict/list traversal

**Alternatives Considered**:

| Library | Pros | Cons | Verdict |
|---------|------|------|---------|
| **Manual JSON parsing** ✅ | • No dependencies<br>• Full control<br>• Lightweight<br>• Simple | • Custom code to maintain<br>• No validation | **SELECTED** |
| **spdx-tools** | • Official SPDX library<br>• Complete validation<br>• Handles edge cases | • 600KB package<br>• External dependency<br>• Overkill for read-only | Not needed |
| **license-expression** | • License parsing | • Doesn't parse full SPDX<br>• Only for license strings | Wrong tool |

### 3.3 Excel Generation

**Decision**: Use `openpyxl`

**Rationale**:
- **Best for multi-sheet workbooks**: Native support for multiple sheets (direct vs transitive)
- **Cell formatting**: Can add headers, freeze panes, auto-filter, column widths
- **Read/write capable**: Could support incremental updates in future
- **Mature and stable**: Well-maintained with good documentation
- **Moderate performance**: Fast enough for 10k+ dependencies

**Alternatives Considered**:

| Library | Pros | Cons | Verdict |
|---------|------|------|---------|
| **openpyxl** ✅ | • Multi-sheet support<br>• Formatting options<br>• Mature library | • Moderate performance | **SELECTED** |
| **xlsxwriter** | • Fast for large files<br>• Rich formatting | • Write-only<br>• Cannot read/modify | Limited flexibility |
| **pandas + openpyxl** | • DataFrame convenience | • Pandas is heavyweight<br>• We don't need data analysis | Unnecessary dependency |

### Implementation Notes

**Core Dependencies** (minimal):
```
requests>=2.31.0
openpyxl>=3.1.0
python-dotenv>=1.0.0
```

**Dev Dependencies**:
```
pytest>=7.4.0
pytest-mock>=3.12.0
black>=23.0.0
ruff>=0.1.0
mypy>=1.0.0
```

---

## Research Area 4: Code Maintainability Practices

### Decision: Apply Python best practices for long-term maintainability

### Rationale

User explicitly requested "easily maintainable code." This requires:

1. **Type Hints**: Full type annotations for all functions (PEP 484)
2. **Module Organization**: Clear separation of concerns (see project structure)
3. **Error Handling**: Comprehensive exception handling with clear error messages
4. **Testing**: High test coverage (target 80%+) with unit and integration tests
5. **Documentation**: Docstrings for all public functions, detailed README
6. **Code Quality Tools**: Black for formatting, Ruff for linting
7. **Progress Logging**: Detailed logging for long-running operations

### Structure Pattern

```python
# Example module structure
src/get_dependencies/
├── models.py           # Data classes (Repository, Dependency, ScanResult)
├── github_client.py    # GitHub API interaction (REST calls, auth)
├── sbom_parser.py      # SPDX parsing logic
├── aggregator.py       # Deduplication and data aggregation
├── excel_exporter.py   # Excel file generation
├── rate_limiter.py     # Rate limit tracking
└── cli.py              # CLI entry point with argparse
```

**Each module has**:
- Single responsibility
- Type-hinted interfaces
- Comprehensive docstrings
- Unit tests in parallel test structure

---

## Summary of Decisions

| Decision Area | Choice | Key Benefit |
|---------------|--------|-------------|
| **Authentication** | GitHub App installation tokens | 15k/hour rate limit, secure, scalable |
| **API Strategy** | SBOM Export REST API | Simple, efficient, 1 call per repo |
| **GitHub Client** | `requests` (manual REST) | Lightweight, full control |
| **SPDX Parsing** | Manual JSON parsing | Zero dependencies, simple, sufficient |
| **Excel Library** | `openpyxl` | Multi-sheet support, formatting capabilities |
| **Maintainability** | Type hints, testing, clear structure | Long-term code quality |

---

## Next Steps

Proceed to Phase 1:
1. Create `data-model.md` defining entities (Repository, Dependency, ScanResult)
2. Define contracts for GitHub API responses
3. Generate `quickstart.md` for setup and usage
4. Update agent context with technology choices
