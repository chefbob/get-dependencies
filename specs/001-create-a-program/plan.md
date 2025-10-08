# Implementation Plan: Organization Dependency Inventory System

**Branch**: `001-create-a-program` | **Date**: 2025-10-08 | **Spec**: [spec.md](./spec.md)
**Input**: Feature specification from `/specs/001-create-a-program/spec.md`
**User Planning Input**: Python script with GitHub Actions workflow, OAuth token authentication, explore GitHub App, weekly automated execution, maintainable code

**Note**: This template is filled in by the `/speckit.plan` command. See `.specify/templates/commands/plan.md` for the execution workflow.

## Summary

Build a Python-based tool that scans all active GitHub repositories in an organization to generate a comprehensive dependency inventory. The tool will use GitHub's SBOM Export API to retrieve dependencies, versions, and licenses, then export the data to an Excel spreadsheet with separate sheets for direct and transitive dependencies. The solution includes a GitHub Actions workflow for automated weekly execution with built-in authentication and rate limit handling.

## Technical Context

**Language/Version**: Python 3.11+
**Primary Dependencies**:
- `requests` (GitHub REST API calls)
- `openpyxl` (Excel file generation with multiple sheets)
- `python-dotenv` (environment variable management)
- GitHub authentication will be handled by github action that calls the script
- SPDX parsing: Manual JSON parsing using standard library

**Storage**: File-based (Excel .xlsx output, optional JSON cache for incremental scans)
**Testing**: pytest with pytest-mock for API mocking
**Target Platform**: GitHub Actions (ubuntu-latest runner), local CLI execution
**Project Type**: Single CLI application
**Performance Goals**:
- Complete scan of 100 repositories in under 30 minutes
- Handle up to 1000 repositories without manual intervention
- Stay within GitHub API rate limits (5000 req/hour authenticated)

**Constraints**:
- Must respect GitHub rate limits with automatic throttling
- Less than 5% failure rate for accessible repositories
- Excel file must be readable by standard applications
- Support for both GitHub Actions authentication and manual token input

**Scale/Scope**:
- Up to 1000 repositories per organization
- Support all package ecosystems GitHub Dependency Graph tracks
- Track 10,000+ unique dependencies across organization
- Weekly automated execution via GitHub Actions

**Authentication Approach**: NEEDS CLARIFICATION: Compare OAuth App tokens, GitHub App installation tokens, and workflow GITHUB_TOKEN for automated execution

**API Strategy**: NEEDS CLARIFICATION: Validate SBOM API vs GraphQL API for rate limit efficiency and direct/transitive dependency distinction

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

**Status**: ⚠️ NO CONSTITUTION DEFINED

The constitution file (`.specify/memory/constitution.md`) contains only placeholder content with no defined principles or constraints. This feature will proceed with industry best practices:

- **Testing**: pytest-based unit and integration tests
- **Code Quality**: Type hints, docstrings, linting (ruff/black)
- **Error Handling**: Comprehensive exception handling with clear error messages
- **Maintainability**: Modular design with clear separation of concerns
- **Documentation**: README, inline comments, and quickstart guide

**Re-evaluation after Phase 1**: Will verify that design adheres to these practices.

## Project Structure

### Documentation (this feature)

```
specs/[###-feature]/
├── plan.md              # This file (/speckit.plan command output)
├── research.md          # Phase 0 output (/speckit.plan command)
├── data-model.md        # Phase 1 output (/speckit.plan command)
├── quickstart.md        # Phase 1 output (/speckit.plan command)
├── contracts/           # Phase 1 output (/speckit.plan command)
└── tasks.md             # Phase 2 output (/speckit.tasks command - NOT created by /speckit.plan)
```

### Source Code (repository root)

```
src/
├── get_dependencies/
│   ├── __init__.py
│   ├── cli.py              # Main CLI entry point with argument parsing
│   ├── github_client.py    # GitHub API wrapper (REST + auth handling)
│   ├── sbom_parser.py      # SPDX/SBOM JSON parsing logic
│   ├── repository_scanner.py  # Orchestrates multi-repo scanning
│   ├── dependency_aggregator.py  # Deduplication and data aggregation
│   ├── excel_exporter.py   # Excel file generation with formatting
│   ├── rate_limiter.py     # Rate limit tracking and throttling
│   └── models.py           # Data models (Repository, Dependency, License)

tests/
├── unit/
│   ├── test_sbom_parser.py
│   ├── test_dependency_aggregator.py
│   ├── test_excel_exporter.py
│   └── test_rate_limiter.py
├── integration/
│   ├── test_github_client.py  # Uses mock API responses
│   └── test_end_to_end.py     # Full workflow with test fixtures
└── fixtures/
    └── sample_sbom.json       # Example SBOM responses

.github/
└── workflows/
    └── weekly-dependency-scan.yml  # Scheduled GitHub Actions workflow

pyproject.toml              # Python project configuration (Poetry/setuptools)
requirements.txt            # Pinned dependencies
README.md                   # Project documentation
.env.example                # Example environment variables
```

**Structure Decision**: Single project structure chosen as this is a standalone CLI tool with no frontend/backend split. Using a package-based layout (`src/get_dependencies/`) follows modern Python best practices and enables easy distribution via PyPI if needed. The GitHub Actions workflow is co-located in the repository for automated execution.

## Complexity Tracking

*Fill ONLY if Constitution Check has violations that must be justified*

N/A - No constitution violations as constitution is not defined. Design follows standard Python CLI application patterns with appropriate separation of concerns.

---

## Post-Design Constitution Re-evaluation

**Date**: 2025-10-08
**Status**: ✅ PASSED

Since no constitution is defined, the design has been evaluated against industry best practices:

### Testing Strategy
- ✅ Unit tests for all core modules (parser, aggregator, exporter)
- ✅ Integration tests for GitHub API interactions with mocks
- ✅ Fixtures for sample SBOM data
- ✅ pytest-based testing framework

### Code Quality
- ✅ Type hints on all functions (Python 3.11+)
- ✅ Docstrings for public APIs
- ✅ Black for code formatting
- ✅ Ruff for linting
- ✅ Modular design with clear separation of concerns

### Maintainability
- ✅ Clear module boundaries (client, parser, aggregator, exporter)
- ✅ Data models defined with dataclasses
- ✅ Comprehensive error handling
- ✅ Detailed logging for debugging
- ✅ Configuration via environment variables and CLI args

### Documentation
- ✅ Quickstart guide for developers
- ✅ API contracts documented
- ✅ Data model specification
- ✅ CLI interface specification
- ✅ GitHub Actions integration guide

**Conclusion**: Design adheres to Python best practices and meets user requirement for "easily maintainable code."
