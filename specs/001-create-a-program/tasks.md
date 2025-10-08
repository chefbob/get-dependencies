# Implementation Tasks: Organization Dependency Inventory System

**Feature**: 001-create-a-program
**Branch**: `001-create-a-program`
**Created**: 2025-10-08
**Total Tasks**: 47

## Overview

This document provides the complete implementation roadmap for the dependency scanner tool. Tasks are organized by user story priority (P1 → P2 → P3) to enable incremental delivery and independent testing.

**Implementation Strategy**: TDD (Test-Driven Development) - Write tests before implementation

**Deliverables**:
- Python CLI tool for scanning GitHub organizations
- Excel reports with direct/transitive dependencies
- GitHub Actions workflow for weekly automated scans
- Comprehensive test suite

---

## Phase 1: Project Setup & Infrastructure

**Goal**: Initialize project structure, dependencies, and development environment

**Duration**: ~2-4 hours

### T001: [Setup] Initialize Python Project Structure [P]
**File**: `/` (project root)
**Description**: Create the Python package structure following src-layout best practices
**Actions**:
1. Create directory structure:
   ```
   src/get_dependencies/
   tests/unit/
   tests/integration/
   tests/fixtures/
   .github/workflows/
   ```
2. Create empty `__init__.py` files in all Python directories
3. Create `.gitignore` for Python projects (venv, __pycache__, *.pyc, .pytest_cache, etc.)

**Acceptance**: Directory structure matches plan.md, all directories exist

---

### T002: [Setup] Configure Python Dependencies [P]
**File**: `/pyproject.toml`, `/requirements.txt`, `/requirements-dev.txt`
**Description**: Define project dependencies and configuration
**Actions**:
1. Create `requirements.txt`:
   ```
   requests>=2.31.0
   openpyxl>=3.1.0
   python-dotenv>=1.0.0
   ```
2. Create `requirements-dev.txt`:
   ```
   pytest>=7.4.0
   pytest-mock>=3.12.0
   pytest-cov>=4.1.0
   black>=23.0.0
   ruff>=0.1.0
   mypy>=1.0.0
   ```
3. Create `pyproject.toml` with project metadata:
   - name: "get-dependencies"
   - version: "0.1.0"
   - requires-python: ">=3.11"
   - entry point: `get-dependencies = get_dependencies.cli:main`

**Acceptance**: All dependency files exist, can run `pip install -r requirements.txt`

---

### T003: [Setup] Create Development Configuration Files [P]
**File**: `/.env.example`, `/pytest.ini`, `/pyproject.toml` (tool configs)
**Description**: Configure development tools (pytest, black, ruff, mypy)
**Actions**:
1. Create `.env.example`:
   ```
   GITHUB_TOKEN=your_token_here
   GITHUB_API_URL=https://api.github.com
   ```
2. Add to `pyproject.toml`:
   - [tool.pytest.ini_options]: testpaths, python_files patterns
   - [tool.black]: line-length = 100
   - [tool.ruff]: select rules, ignore patterns
   - [tool.mypy]: strict = true, ignore_missing_imports = true
3. Create `pytest.ini` if needed for additional pytest configuration

**Acceptance**: Tools can be run without errors (black --check, ruff check, mypy)

---

## Phase 2: Foundational Components (Prerequisites for All Stories)

**Goal**: Build core models and utilities needed by all user stories

**Duration**: ~4-6 hours

**Note**: These tasks MUST complete before any user story implementation begins

---

### T004: [Foundation] Define Data Models
**File**: `/src/get_dependencies/models.py`
**Description**: Implement all dataclass models from data-model.md
**Actions**:
1. Create dataclasses with type hints:
   - `Repository`: owner, name, full_name, is_archived, default_branch, visibility, has_dependency_graph, sbom_url
   - `License`: spdx_identifier, name, url, is_unknown, display_name property
   - `Dependency`: name, version, ecosystem, license, purl, spdx_id, relationship_type, dependency_key property
   - `DependencyUsage`: dependency, repositories (Set[str]), usage_count property, add_repository method
   - `ScanResult`: organization, scan_timestamp, total_repositories, scanned_repositories, failed_repositories, direct_dependencies, transitive_dependencies, properties for unique_direct_count, unique_transitive_count, success_rate
   - `RepositoryError`: repository_full_name, error_type, error_message, timestamp
   - `RateLimitStatus`: limit, remaining, reset_timestamp, used, properties for percentage_used, should_throttle
2. Add imports: `from dataclasses import dataclass, field`; `from typing import Optional, Set, Dict, List`; `from datetime import datetime`
3. Add validation in `__post_init__` where needed
4. Add comprehensive docstrings for each class and method

**Acceptance**: All models defined, can be imported, all properties work correctly

---

### T005: [Foundation] Test Data Models
**File**: `/tests/unit/test_models.py`
**Description**: Unit tests for all data models
**Actions**:
1. Test Repository: creation, validation, full_name pattern
2. Test License: display_name property, NOASSERTION handling, is_unknown flag
3. Test Dependency: dependency_key generation, ecosystem validation
4. Test DependencyUsage: add_repository, usage_count calculation
5. Test ScanResult: unique counts, success_rate calculation
6. Test RepositoryError: all error types
7. Test RateLimitStatus: percentage_used, should_throttle logic

**Acceptance**: All tests pass, >90% code coverage for models.py

---

### T006: [Foundation] Implement Rate Limiter
**File**: `/src/get_dependencies/rate_limiter.py`
**Description**: Track and manage GitHub API rate limits
**Actions**:
1. Create `RateLimiter` class:
   - `check_rate_limit()`: Query GitHub rate limit endpoint
   - `should_wait()`: Determine if throttling needed
   - `wait_for_rate_limit()`: Sleep until limit resets
   - `get_wait_time()`: Calculate seconds until reset
2. Parse rate limit from response headers (x-ratelimit-*)
3. Implement exponential backoff for rate limit errors
4. Add logging for rate limit status

**Acceptance**: Can check rate limits, calculates wait times correctly

---

### T007: [Foundation] Test Rate Limiter
**File**: `/tests/unit/test_rate_limiter.py`
**Description**: Unit tests for rate limiting logic
**Actions**:
1. Test check_rate_limit with mocked API responses
2. Test should_wait with different thresholds (10%, 5%, 0%)
3. Test wait_for_rate_limit calculates correct sleep time
4. Test rate limit parsing from headers
5. Test exponential backoff logic

**Acceptance**: All tests pass, rate limiting logic validated

---

### T008: [Foundation] Create Test Fixtures
**File**: `/tests/fixtures/sample_sbom.json`, `/tests/fixtures/sample_repositories.json`
**Description**: Create realistic test data for integration tests
**Actions**:
1. Create `sample_sbom.json`: Complete SPDX 2.3 SBOM with:
   - Multiple packages (npm, pip, maven ecosystems)
   - Mix of direct and transitive dependencies
   - Various license types (MIT, Apache, GPL, NOASSERTION)
   - PURL references in externalRefs
2. Create `sample_repositories.json`: Array of repository objects matching GitHub API format
3. Create `sample_rate_limit.json`: Rate limit API response

**Acceptance**: Fixtures are valid JSON, match GitHub API structure

---

## Phase 3: User Story 1 (P1) - Generate Complete Dependency Report

**Goal**: Core functionality - scan organization and produce dependency spreadsheet

**Priority**: P1 (MVP)

**Independent Test**: Scan org with 10 repos → produces Excel with dependencies, versions, licenses

**Duration**: ~8-12 hours

---

### T009: [US1] Test GitHub Client - List Repositories
**File**: `/tests/unit/test_github_client.py`
**Description**: Tests for listing organization repositories
**Actions**:
1. Test `list_organization_repositories()` with mocked response
2. Test pagination handling (Link header parsing)
3. Test filtering archived repositories
4. Test authentication header inclusion
5. Test error handling (404, 401, 403)

**Acceptance**: Tests written, currently failing (TDD)

---

### T010: [US1] Implement GitHub Client - List Repositories
**File**: `/src/get_dependencies/github_client.py`
**Description**: Fetch all active repositories from GitHub organization
**Actions**:
1. Create `GitHubClient` class with `__init__(token: str, base_url: str)`
2. Implement `list_organization_repositories(org: str) -> List[Repository]`:
   - GET `/orgs/{org}/repos?type=all&per_page=100`
   - Parse pagination from Link header
   - Filter out archived repos
   - Convert JSON to Repository models
   - Handle authentication via Bearer token
3. Add error handling for API errors
4. Add logging for API calls

**Acceptance**: Tests from T009 pass, can fetch real org repos

---

### T011: [US1] Test GitHub Client - Fetch SBOM
**File**: `/tests/unit/test_github_client.py`
**Description**: Tests for fetching repository SBOM
**Actions**:
1. Test `fetch_sbom(owner: str, repo: str) -> dict` with fixture
2. Test 403 error when dependency graph disabled
3. Test 404 error when repo not found
4. Test 503 error (SBOM still generating)
5. Test retry logic for 503

**Acceptance**: Tests written, currently failing (TDD)

---

### T012: [US1] Implement GitHub Client - Fetch SBOM
**File**: `/src/get_dependencies/github_client.py`
**Description**: Fetch SBOM from GitHub Dependency Graph API
**Actions**:
1. Implement `fetch_sbom(owner: str, repo: str) -> dict`:
   - GET `/repos/{owner}/{repo}/dependency-graph/sbom`
   - Add headers: Accept, Authorization, X-GitHub-Api-Version
   - Return JSON response as dict
2. Handle 503 with retry (max 3 attempts, exponential backoff)
3. Raise specific exceptions for 403 (no dependency graph), 404 (not found)
4. Add logging for SBOM fetches

**Acceptance**: Tests from T011 pass, can fetch real SBOMs

---

### T013: [US1] Test SBOM Parser
**File**: `/tests/unit/test_sbom_parser.py`
**Description**: Tests for parsing SPDX SBOM JSON
**Actions**:
1. Test `parse_sbom(sbom_json: dict) -> Tuple[List[Dependency], List[Dependency]]` with fixtures
2. Test direct dependency detection (root relationships)
3. Test transitive dependency detection (package relationships)
4. Test ecosystem extraction from PURL
5. Test license parsing (concluded, declared, NOASSERTION)
6. Test handling missing fields (no PURL, no license)
7. Test empty packages array
8. Test invalid SBOM structure

**Acceptance**: Tests written, currently failing (TDD)

---

### T014: [US1] Implement SBOM Parser
**File**: `/src/get_dependencies/sbom_parser.py`
**Description**: Parse SPDX SBOM JSON into Dependency objects
**Actions**:
1. Implement `parse_sbom(sbom_json: dict) -> Tuple[List[Dependency], List[Dependency]]`:
   - Parse packages[] array into Dependency objects
   - Extract ecosystem from externalRefs PURL (pkg:pypi/name → "pypi")
   - Get root element from documentDescribes[0]
   - Parse relationships[] to determine direct vs transitive:
     - If spdxElementId == root: direct dependency
     - Otherwise: transitive dependency
   - Handle NOASSERTION and NONE license values
2. Create helper `convert_package_to_dependency(pkg: dict) -> Dependency`
3. Use defensive .get() for all dict accesses
4. Add error handling for malformed SBOM

**Acceptance**: Tests from T013 pass, parses real GitHub SBOMs correctly

---

### T015: [US1] Test Dependency Aggregator
**File**: `/tests/unit/test_dependency_aggregator.py`
**Description**: Tests for deduplication and aggregation logic
**Actions**:
1. Test `aggregate_dependencies()` with multiple repos
2. Test deduplication by dependency_key
3. Test repository tracking per dependency
4. Test separating direct vs transitive
5. Test usage count calculation

**Acceptance**: Tests written, currently failing (TDD)

---

### T016: [US1] Implement Dependency Aggregator
**File**: `/src/get_dependencies/dependency_aggregator.py`
**Description**: Deduplicate and aggregate dependencies across repositories
**Actions**:
1. Create `DependencyAggregator` class
2. Implement `aggregate(repo_dependencies: Dict[str, Tuple[List[Dependency], List[Dependency]]]) -> ScanResult`:
   - Create DependencyUsage for each unique dependency
   - Track which repositories use each dependency
   - Separate direct and transitive aggregations
   - Build ScanResult with stats
3. Use dependency_key for deduplication
4. Handle multiple versions of same package

**Acceptance**: Tests from T015 pass, correctly deduplicates

---

### T017: [US1] Test Excel Exporter - Basic Structure
**File**: `/tests/unit/test_excel_exporter.py`
**Description**: Tests for Excel file generation
**Actions**:
1. Test `export_to_excel(scan_result: ScanResult, output_path: str)` creates file
2. Test file has 4 sheets: Direct Dependencies, Transitive Dependencies, Summary, Errors
3. Test sheet headers match spec
4. Test data row format
5. Test handling empty results

**Acceptance**: Tests written, currently failing (TDD)

---

### T018: [US1] Implement Excel Exporter - Basic Structure
**File**: `/src/get_dependencies/excel_exporter.py`
**Description**: Generate Excel files with dependency data
**Actions**:
1. Create `ExcelExporter` class
2. Implement `export_to_excel(scan_result: ScanResult, output_path: str)`:
   - Create workbook with openpyxl
   - Create sheets: "Direct Dependencies", "Transitive Dependencies", "Summary", "Errors"
   - Add headers with bold formatting
   - Write Direct Dependencies sheet:
     - Columns: Package Name, Version, Ecosystem, License, Used By (Count), Repositories
     - One row per dependency from scan_result.direct_dependencies
   - Write Transitive Dependencies sheet (same structure)
   - Write Summary sheet (key-value pairs)
   - Write Errors sheet (if failures exist)
   - Auto-size columns
   - Save workbook

**Acceptance**: Tests from T017 pass, generates valid Excel files

---

### T019: [US1] Test Repository Scanner - Orchestration
**File**: `/tests/integration/test_repository_scanner.py`
**Description**: Integration tests for scanning orchestration
**Actions**:
1. Test `scan_organization(org: str) -> ScanResult` with mocked GitHub client
2. Test concurrent repository scanning
3. Test handling individual repository failures
4. Test rate limit integration
5. Test partial results when some repos fail

**Acceptance**: Tests written, currently failing (TDD)

---

### T020: [US1] Implement Repository Scanner - Orchestration
**File**: `/src/get_dependencies/repository_scanner.py`
**Description**: Orchestrate scanning of all repos in organization
**Actions**:
1. Create `RepositoryScanner` class with dependencies: GitHubClient, RateLimiter
2. Implement `scan_organization(org: str) -> ScanResult`:
   - Fetch all repositories
   - For each repository (with concurrency limit=10):
     - Check rate limit before each request
     - Fetch SBOM
     - Parse SBOM
     - Track successes and failures
     - Log progress
   - Aggregate all dependencies
   - Return ScanResult
3. Use ThreadPoolExecutor for concurrent scanning
4. Handle exceptions per repository, continue on failures
5. Create RepositoryError for each failure

**Acceptance**: Tests from T019 pass, scans multiple repos

---

### T021: [US1] Test CLI - Basic Arguments
**File**: `/tests/integration/test_cli.py`
**Description**: Tests for CLI argument parsing and execution
**Actions**:
1. Test CLI accepts organization positional argument
2. Test --token option
3. Test --output option with custom path
4. Test --help displays usage
5. Test --version displays version
6. Test error message for missing arguments

**Acceptance**: Tests written, currently failing (TDD)

---

### T022: [US1] Implement CLI - Basic Arguments
**File**: `/src/get_dependencies/cli.py`
**Description**: Command-line interface for the tool
**Actions**:
1. Create `main()` function as entry point
2. Use argparse to define:
   - Positional: organization (required)
   - Options: --token, --output, --verbose, --quiet, --version
3. Validate arguments (org name format, token presence)
4. Load token from environment if not provided
5. Set up logging based on verbose/quiet flags
6. Call RepositoryScanner.scan_organization()
7. Call ExcelExporter.export_to_excel()
8. Print summary to stdout
9. Handle exceptions and exit with appropriate codes (0=success, 1=error, 2=auth error, 3=not found)

**Acceptance**: Tests from T021 pass, CLI runs successfully

---

### T023: [US1] End-to-End Integration Test
**File**: `/tests/integration/test_end_to_end.py`
**Description**: Full workflow test with mocked GitHub API
**Actions**:
1. Mock GitHub API responses (repos list, SBOM per repo)
2. Run full CLI workflow: CLI → Scanner → Parser → Aggregator → Exporter
3. Verify Excel file created with correct data
4. Verify all dependencies found and deduplicated
5. Verify summary statistics correct

**Acceptance**: Test passes, demonstrates complete US1 functionality

---

### T024: [US1] Documentation - README and Usage
**File**: `/README.md`
**Description**: Basic usage documentation
**Actions**:
1. Add project description and purpose
2. Add installation instructions
3. Add basic usage examples:
   ```bash
   export GITHUB_TOKEN="your_token"
   get-dependencies my-organization
   ```
4. Add authentication setup (PAT vs GitHub App)
5. Add output description (Excel sheets)
6. Add troubleshooting section

**Acceptance**: README clear, covers basic usage

---

**✓ Checkpoint US1**: At this point, User Story 1 is complete and independently testable. The tool can scan an organization and generate a basic dependency report.

---

## Phase 4: User Story 2 (P2) - Track Scan Progress

**Goal**: Add progress indicators and logging for long-running scans

**Priority**: P2

**Independent Test**: Run scan on 50+ repos → see progress updates showing repos processed and remaining

**Duration**: ~3-4 hours

**Dependencies**: Requires US1 complete

---

### T025: [US2] Test Progress Reporter
**File**: `/tests/unit/test_progress_reporter.py`
**Description**: Tests for progress tracking and display
**Actions**:
1. Test `ProgressReporter` initialization with total count
2. Test `update(current, repo_name)` displays progress bar
3. Test percentage calculation
4. Test ETA calculation based on elapsed time
5. Test progress output formatting

**Acceptance**: Tests written, currently failing (TDD)

---

### T026: [US2] Implement Progress Reporter
**File**: `/src/get_dependencies/progress_reporter.py`
**Description**: Track and display scan progress
**Actions**:
1. Create `ProgressReporter` class:
   - `__init__(total: int, quiet: bool)`
   - `start()`: Record start time
   - `update(current: int, repo_name: str)`: Update progress
   - `complete()`: Show completion message
2. Display format: `Progress: [=====>    ] 50% (50/100 repos) - Currently: my-org/repo-name`
3. Calculate ETA based on average time per repo
4. Respect quiet mode flag
5. Use carriage return (\r) for in-place updates

**Acceptance**: Tests from T025 pass, displays readable progress

---

### T027: [US2] Test Enhanced Logging
**File**: `/tests/unit/test_logging.py`
**Description**: Tests for detailed logging functionality
**Actions**:
1. Test log levels (DEBUG, INFO, WARNING, ERROR)
2. Test log formatting (timestamp, level, message)
3. Test file logging with --log-file option
4. Test verbose mode enables DEBUG logging
5. Test quiet mode suppresses INFO/DEBUG

**Acceptance**: Tests written, currently failing (TDD)

---

### T028: [US2] Implement Enhanced Logging
**File**: `/src/get_dependencies/cli.py` (update logging setup)
**Description**: Add comprehensive logging throughout application
**Actions**:
1. Configure logging in cli.py:
   - Format: `[%(asctime)s] %(levelname)s: %(message)s`
   - Default level: INFO
   - Verbose: DEBUG
   - Quiet: WARNING only
2. Add logging statements in:
   - github_client.py: Each API call, rate limits
   - repository_scanner.py: Start/end scan, each repo, failures
   - sbom_parser.py: Parsing start/end, package counts
   - excel_exporter.py: Export start/end, sheet creation
3. Log to file if --log-file provided
4. Include repository names, counts, timings

**Acceptance**: Tests from T027 pass, logs are comprehensive

---

### T029: [US2] Integrate Progress into Repository Scanner
**File**: `/src/get_dependencies/repository_scanner.py` (update)
**Description**: Add progress tracking to scan workflow
**Actions**:
1. Add ProgressReporter to RepositoryScanner
2. Call progress.update() after each repository scanned
3. Display: current repo name, count, percentage
4. Show rate limit status when throttling
5. Display pause message when waiting for rate limit reset
6. Show final summary with timing

**Acceptance**: Progress updates during scans, timing accurate

---

### T030: [US2] Test CLI Progress Options
**File**: `/tests/integration/test_cli.py` (add tests)
**Description**: Tests for progress-related CLI options
**Actions**:
1. Test --verbose enables detailed logging
2. Test --quiet suppresses progress
3. Test --log-file writes to file
4. Test progress output format
5. Test rate limit warning messages

**Acceptance**: Tests pass, options work as expected

---

### T031: [US2] Update CLI with Progress Options
**File**: `/src/get_dependencies/cli.py` (update)
**Description**: Add CLI options for progress control
**Actions**:
1. Add argparse options:
   - --verbose / -v: Enable DEBUG logging
   - --quiet / -q: Suppress progress, show only errors
   - --log-file PATH: Write logs to file
2. Pass quiet flag to ProgressReporter
3. Configure logging based on options
4. Update help text with new options

**Acceptance**: Tests from T030 pass, options functional

---

**✓ Checkpoint US2**: Progress tracking complete. Users can monitor long-running scans.

---

## Phase 5: User Story 3 (P3) - Filter and Identify License Risks

**Goal**: Add Excel formatting to highlight license risks

**Priority**: P3

**Independent Test**: Generate report → Excel has sortable columns, unknown licenses flagged

**Duration**: ~2-3 hours

**Dependencies**: Requires US1 complete

---

### T032: [US3] Test Excel Formatting - License Highlighting
**File**: `/tests/unit/test_excel_exporter.py` (add tests)
**Description**: Tests for license risk formatting
**Actions**:
1. Test unknown licenses highlighted in yellow
2. Test copyleft licenses (GPL, AGPL) highlighted in orange
3. Test permissive licenses (MIT, Apache) no highlighting
4. Test auto-filter enabled on headers
5. Test columns frozen for scrolling

**Acceptance**: Tests written, currently failing (TDD)

---

### T033: [US3] Implement Excel Formatting - License Highlighting
**File**: `/src/get_dependencies/excel_exporter.py` (update)
**Description**: Add conditional formatting for license risks
**Actions**:
1. Import openpyxl formatting: PatternFill, Font
2. Define color scheme:
   - Unknown: Yellow fill
   - GPL/AGPL/copyleft: Orange fill
   - Others: No highlighting
3. Apply formatting to License column:
   - Check license value per row
   - Apply PatternFill based on risk level
4. Add auto-filter to all sheets
5. Freeze top row (headers)
6. Bold headers

**Acceptance**: Tests from T032 pass, Excel has visual indicators

---

### T034: [US3] Test License Classification
**File**: `/tests/unit/test_license_classifier.py`
**Description**: Tests for classifying license types
**Actions**:
1. Test classify_license(spdx_id: str) -> str returns risk level
2. Test permissive licenses: MIT, Apache-2.0, BSD-*
3. Test copyleft licenses: GPL-*, AGPL-*, LGPL-*
4. Test unknown: NOASSERTION, None, empty
5. Test compound licenses: "MIT OR Apache-2.0"

**Acceptance**: Tests written, currently failing (TDD)

---

### T035: [US3] Implement License Classification
**File**: `/src/get_dependencies/license_classifier.py`
**Description**: Classify licenses by risk level
**Actions**:
1. Create `LicenseClassifier` class
2. Implement `classify(spdx_identifier: str) -> str`:
   - Return "permissive", "copyleft", "weak-copyleft", or "unknown"
3. Define license lists:
   - Permissive: MIT, Apache-2.0, BSD-2-Clause, BSD-3-Clause, ISC, 0BSD
   - Copyleft: GPL-2.0, GPL-3.0, AGPL-3.0
   - Weak-copyleft: LGPL-2.1, LGPL-3.0, MPL-2.0, EPL-2.0
   - Unknown: NOASSERTION, None
4. Handle compound licenses (OR, AND)

**Acceptance**: Tests from T034 pass, classification accurate

---

### T036: [US3] Update Excel Exporter with Classification
**File**: `/src/get_dependencies/excel_exporter.py` (update)
**Description**: Integrate license classification into export
**Actions**:
1. Use LicenseClassifier when writing dependency rows
2. Apply colors based on classification:
   - unknown → yellow
   - copyleft → orange
   - weak-copyleft → light orange
   - permissive → no fill
3. Sort dependencies by license risk level (copyleft first)
4. Add risk level as optional column

**Acceptance**: Excel shows license risks visually

---

### T037: [US3] Add License Summary to Report
**File**: `/src/get_dependencies/excel_exporter.py` (update)
**Description**: Add license breakdown to Summary sheet
**Actions**:
1. Count dependencies by license type
2. Add to Summary sheet:
   - Permissive Licenses: X dependencies
   - Copyleft Licenses: Y dependencies
   - Weak-Copyleft Licenses: Z dependencies
   - Unknown Licenses: N dependencies
3. Add top 10 licenses list
4. Format as table

**Acceptance**: Summary sheet shows license breakdown

---

**✓ Checkpoint US3**: License risk identification complete. Users can quickly spot problematic licenses.

---

## Phase 6: User Story 4 (P3) - Export for Multiple Use Cases

**Goal**: Support multiple output formats (CSV, JSON)

**Priority**: P3

**Independent Test**: Run with --format csv → generates CSV files; --format json → generates JSON

**Duration**: ~2-3 hours

**Dependencies**: Requires US1 complete

---

### T038: [US4] Test CSV Exporter
**File**: `/tests/unit/test_csv_exporter.py`
**Description**: Tests for CSV export functionality
**Actions**:
1. Test `export_to_csv()` creates two files (direct, transitive)
2. Test CSV format correctness
3. Test header row
4. Test data rows with proper escaping
5. Test handling special characters in repository names

**Acceptance**: Tests written, currently failing (TDD)

---

### T039: [US4] Implement CSV Exporter
**File**: `/src/get_dependencies/csv_exporter.py`
**Description**: Export dependencies to CSV format
**Actions**:
1. Create `CSVExporter` class
2. Implement `export_to_csv(scan_result: ScanResult, output_prefix: str)`:
   - Create `{prefix}-direct-dependencies.csv`
   - Create `{prefix}-transitive-dependencies.csv`
   - Columns: Package Name, Version, Ecosystem, License, Used By (Count), Repositories
   - Use csv.writer with proper quoting
   - Handle newlines and commas in repository lists
3. Sort by package name

**Acceptance**: Tests from T038 pass, generates valid CSVs

---

### T040: [US4] Test JSON Exporter
**File**: `/tests/unit/test_json_exporter.py`
**Description**: Tests for JSON export functionality
**Actions**:
1. Test `export_to_json()` creates single JSON file
2. Test JSON structure matches spec
3. Test datetime serialization
4. Test Set serialization (convert to lists)
5. Test nested objects

**Acceptance**: Tests written, currently failing (TDD)

---

### T041: [US4] Implement JSON Exporter
**File**: `/src/get_dependencies/json_exporter.py`
**Description**: Export dependencies to JSON format
**Actions**:
1. Create `JSONExporter` class
2. Implement `export_to_json(scan_result: ScanResult, output_path: str)`:
   - Use dataclasses.asdict() to convert ScanResult
   - Convert datetime objects to ISO 8601 strings
   - Convert Sets to sorted lists
   - Pretty-print with indent=2
   - Structure:
     ```json
     {
       "organization": "...",
       "scan_timestamp": "...",
       "direct_dependencies": [...],
       "transitive_dependencies": [...],
       "summary": {...}
     }
     ```

**Acceptance**: Tests from T040 pass, generates valid JSON

---

### T042: [US4] Test CLI Format Option
**File**: `/tests/integration/test_cli.py` (add tests)
**Description**: Tests for --format CLI option
**Actions**:
1. Test --format excel (default)
2. Test --format csv creates two CSV files
3. Test --format json creates single JSON file
4. Test invalid format shows error
5. Test output path naming for each format

**Acceptance**: Tests pass, formats work correctly

---

### T043: [US4] Update CLI with Format Option
**File**: `/src/get_dependencies/cli.py` (update)
**Description**: Add export format selection to CLI
**Actions**:
1. Add --format option: choices=['excel', 'csv', 'json'], default='excel'
2. Route to appropriate exporter based on format:
   - excel → ExcelExporter
   - csv → CSVExporter
   - json → JSONExporter
3. Adjust default output filename based on format:
   - excel: `{org}-dependencies-{date}.xlsx`
   - csv: `{org}-dependencies-{date}` (prefix for two files)
   - json: `{org}-dependencies-{date}.json`
4. Update help text

**Acceptance**: Tests from T042 pass, all formats work

---

**✓ Checkpoint US4**: Multiple export formats complete. Users can choose their preferred format.

---

## Phase 7: Polish & Cross-Cutting Concerns

**Goal**: Final touches, optimization, and automation

**Duration**: ~4-6 hours

---

### T044: [Polish] Create GitHub Actions Workflow
**File**: `/.github/workflows/weekly-dependency-scan.yml`
**Description**: Automated weekly scanning workflow
**Actions**:
1. Create workflow file with:
   - Schedule: cron '0 0 * * 0' (weekly Sunday midnight)
   - Trigger: workflow_dispatch (manual)
   - Job: scan-dependencies
2. Steps:
   - Checkout code
   - Setup Python 3.11
   - Install dependencies
   - Generate GitHub App token (actions/create-github-app-token@v1)
   - Run get-dependencies CLI
   - Upload artifact (Excel file)
   - Optional: Commit to repo
3. Use secrets: APP_ID, APP_PRIVATE_KEY
4. Add permissions: contents: read

**Acceptance**: Workflow file valid, can be triggered manually

---

### T045: [Polish] Add Concurrency Control
**File**: `/src/get_dependencies/cli.py` (update)
**Description**: Allow user to control concurrent scanning
**Actions**:
1. Add --concurrency option (default=10, range 1-50)
2. Pass to RepositoryScanner
3. Use semaphore or ThreadPoolExecutor max_workers
4. Document in help text: higher concurrency = faster scans but more API usage

**Acceptance**: Concurrency configurable, respects limits

---

### T046: [Polish] Add Comprehensive Error Handling
**File**: All modules (update)
**Description**: Ensure graceful error handling throughout
**Actions**:
1. Add try/except blocks for:
   - Network errors (requests.exceptions.*)
   - API errors (4xx, 5xx)
   - File I/O errors
   - Parsing errors
2. Create custom exceptions:
   - `AuthenticationError`
   - `OrganizationNotFoundError`
   - `RateLimitExceededError`
   - `SBOMParseError`
3. Add error messages with troubleshooting hints
4. Ensure cleanup on errors (close files, etc.)

**Acceptance**: All error paths tested, clear error messages

---

### T047: [Polish] Performance Optimization
**File**: `/src/get_dependencies/repository_scanner.py` (update)
**Description**: Optimize scanning performance
**Actions**:
1. Add optional JSON caching:
   - Cache SBOM responses to avoid re-fetching
   - Check cache before API calls
   - Use `--cache-dir` option
2. Batch repository queries where possible
3. Reuse HTTP session (requests.Session)
4. Add timing metrics to logs
5. Profile slow operations

**Acceptance**: Scans complete faster, metrics logged

---

## Summary

### Task Breakdown by Phase

| Phase | Tasks | Duration | Can Start After |
|-------|-------|----------|-----------------|
| Phase 1: Setup | T001-T003 | 2-4 hours | Immediately |
| Phase 2: Foundation | T004-T008 | 4-6 hours | Phase 1 |
| Phase 3: US1 (P1) | T009-T024 | 8-12 hours | Phase 2 |
| Phase 4: US2 (P2) | T025-T031 | 3-4 hours | Phase 3 |
| Phase 5: US3 (P3) | T032-T037 | 2-3 hours | Phase 3 |
| Phase 6: US4 (P3) | T038-T043 | 2-3 hours | Phase 3 |
| Phase 7: Polish | T044-T047 | 4-6 hours | All stories |
| **Total** | **47 tasks** | **25-38 hours** | |

### Parallel Execution Opportunities

**Within Phase 1** (all parallel):
- T001, T002, T003 can run simultaneously (different files)

**Within Phase 2**:
- T004 → T005 (sequential - test depends on implementation)
- T006 → T007 (sequential)
- T008 (parallel with T006-T007)

**Within Phase 3 (US1)** - Groups can be parallelized:
- Group A: T009 → T010 (GitHub Client repos)
- Group B: T011 → T012 (GitHub Client SBOM)
- Group C: T013 → T014 (SBOM Parser)
- Group A, B, C can start in parallel
- T015 → T016 (Aggregator) - depends on T014
- T017 → T018 (Excel Exporter) - depends on T016
- T019 → T020 (Scanner) - depends on T012, T014, T016
- T021 → T022 (CLI) - depends on T020, T018
- T023 (E2E Test) - depends on T022
- T024 (Docs) - parallel with final tasks

**Phase 4, 5, 6 can run in parallel** after Phase 3 complete (different user stories)

### MVP Definition

**Minimum Viable Product** = Phase 1 + Phase 2 + Phase 3 (User Story 1)
- **Tasks**: T001-T024 (24 tasks)
- **Duration**: ~14-22 hours
- **Delivers**: Working CLI tool that scans organizations and produces Excel reports

Additional stories (P2, P3) are enhancements that can be added incrementally.

### Independent Testing Verification

Each user story phase includes independent test criteria:

| User Story | Test Verification |
|------------|-------------------|
| US1 (P1) | Provide org name → get Excel with all dependencies, versions, licenses |
| US2 (P2) | Scan 50+ repos → see progress bar, timing, current repo |
| US3 (P3) | Open Excel → licenses color-coded, unknown flagged, auto-filter enabled |
| US4 (P3) | Run with --format csv → get CSV files; --format json → get JSON file |

### Dependencies Between Stories

```
Phase 1 (Setup)
    ↓
Phase 2 (Foundation)
    ↓
Phase 3 (US1 - P1) ← MVP Boundary
    ↓
    ├─→ Phase 4 (US2 - P2)
    ├─→ Phase 5 (US3 - P3)
    └─→ Phase 6 (US4 - P3)
    ↓
Phase 7 (Polish) - requires all above
```

**Critical Path**: Phase 1 → Phase 2 → Phase 3 → Phase 7
**Parallel Paths**: Phases 4, 5, 6 can be developed simultaneously after Phase 3

---

## Next Steps

1. **Start with MVP**: Complete T001-T024 for working product
2. **Iterate on enhancements**: Add US2, US3, US4 based on user feedback
3. **Deploy automation**: Set up GitHub Actions workflow (T044)
4. **Monitor and optimize**: Profile performance, improve based on real usage (T047)

The TDD approach ensures quality and maintainability throughout development. Each test provides a clear specification for the implementation that follows.
