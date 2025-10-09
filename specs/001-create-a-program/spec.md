# Feature Specification: GitHub Account Dependency Inventory System

**Feature Branch**: `001-create-a-program`
**Created**: 2025-10-08
**Updated**: 2025-10-08 (Added user account support)
**Status**: Draft
**Input**: User description: "Create a program that loops through all active GitHub repos in an organization and gets all of the dependencies.  It needs to remove duplicate dependencies and then publish a spreadsheet with the dependencies, the version and the open source license of the dependency.  Keep in mind that some organizations have hundreds or even thousands of repos so we'll have to make sure we don't hit any rate limits."

**Update Note**: Implementation extended to support both GitHub organizations and individual user accounts, with automatic detection of account type.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Generate Complete Dependency Report (Priority: P1)

An engineering manager or compliance officer needs to understand all software dependencies used across their GitHub account's repositories (organization or individual user) to assess security vulnerabilities, license compliance risks, and technical debt.

**Why this priority**: This is the core value proposition - producing a comprehensive, deduplicated inventory of all dependencies across a GitHub account. Without this, the tool provides no value.

**Independent Test**: Can be fully tested by providing an account name (organization or user) and valid credentials, running the analysis, and verifying that a spreadsheet is produced containing dependencies from all active repositories with version and license information.

**Acceptance Scenarios**:

1. **Given** an organization with 10 active repositories containing various dependencies, **When** the user runs the dependency scan, **Then** a spreadsheet is generated containing all unique dependencies with their versions and licenses
2. **Given** a user account with personal repositories, **When** the user runs the dependency scan, **Then** a spreadsheet is generated containing all unique dependencies from the user's repositories
3. **Given** multiple repositories using the same dependency at different versions, **When** the scan completes, **Then** the spreadsheet lists each unique dependency-version combination separately
4. **Given** an organization with 500 repositories, **When** the scan runs, **Then** the process completes without exceeding rate limits and produces a complete report

---

### User Story 2 - Track Scan Progress (Priority: P2)

During a long-running scan of a large organization, the user needs visibility into what's happening to understand progress and identify if the scan is stalled or progressing normally.

**Why this priority**: For organizations with hundreds or thousands of repositories, scans may take significant time. Progress feedback prevents user uncertainty and allows early detection of issues.

**Independent Test**: Can be tested by running a scan on an organization with 50+ repositories and verifying that progress indicators show which repositories have been processed and how many remain.

**Acceptance Scenarios**:

1. **Given** a scan is in progress on an organization with 100 repositories, **When** the user checks progress, **Then** they see how many repositories have been processed and how many remain
2. **Given** a repository scan fails due to access permissions, **When** the scan continues to other repositories, **Then** the failure is logged and visible to the user
3. **Given** a scan is approaching rate limits, **When** the system pauses to avoid exceeding limits, **Then** the user is informed about the pause and estimated wait time

---

### User Story 3 - Filter and Identify License Risks (Priority: P3)

A compliance officer needs to identify dependencies with specific license types (e.g., copyleft licenses like GPL) to assess legal risks before releasing products.

**Why this priority**: This adds analytical value on top of the base inventory capability, helping users make decisions from the data rather than just collecting it.

**Independent Test**: Can be tested by generating a report and verifying that dependencies can be filtered or sorted by license type, making it easy to identify specific licenses of concern.

**Acceptance Scenarios**:

1. **Given** a generated dependency report, **When** the user filters for copyleft licenses, **Then** only dependencies with GPL, AGPL, or similar licenses are displayed
2. **Given** dependencies with unknown or missing license information, **When** viewing the report, **Then** these are clearly flagged for manual review

---

### User Story 4 - Export for Multiple Use Cases (Priority: P3)

Users need to share dependency reports with different stakeholders (legal teams, security teams, executives) who may have different tool preferences for viewing data.

**Why this priority**: While the core requirement specifies a spreadsheet, supporting multiple export formats increases the tool's utility across different organizational contexts.

**Independent Test**: Can be tested by generating a report and verifying that it can be exported in multiple formats (CSV, Excel, JSON) that are readable by standard tools.

**Acceptance Scenarios**:

1. **Given** a completed dependency scan, **When** the user requests a CSV export, **Then** a properly formatted CSV file is generated with all dependency information
2. **Given** a completed dependency scan, **When** the user requests an Excel export, **Then** an .xlsx file is generated with formatted columns and sortable data

---

### Edge Cases

- What happens when a repository has no detectable dependency files (no package.json, requirements.txt, go.mod, etc.)?
- How does the system handle private repositories that require authentication?
- What happens when a dependency's license information cannot be automatically determined?
- How does the system handle archived (inactive) repositories vs. active ones?
- What happens when the GitHub organization has more than 1000 repositories (pagination limits)?
- How does the system handle dependencies specified via git URLs or local file paths rather than package registries?
- What happens when a repository uses multiple dependency management systems (e.g., both npm and pip)?
- How does the system handle rate limiting when scanning hundreds of repositories?
- What happens when network connectivity is lost mid-scan?
- How does the system handle dependencies that are no longer available in public registries?

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: System MUST retrieve a list of all active (non-archived) repositories from the specified GitHub account (organization or user)
- **FR-002**: System MUST retrieve all dependencies (including names and versions) from each repository
- **FR-003**: System MUST support all package ecosystems that the data source provides
- **FR-004**: System MUST identify the open source license for each dependency
- **FR-005**: System MUST deduplicate dependencies that appear in multiple repositories
- **FR-006**: System MUST respect rate limits and automatically throttle or pause requests when approaching limits
- **FR-007**: System MUST handle organizations with thousands of repositories without crashing or timing out
- **FR-008**: System MUST generate a spreadsheet output with separate sheets: one for direct dependencies and one for transitive dependencies
- **FR-009**: Each dependency entry MUST include: dependency name, version, license, and which repositories use it
- **FR-010**: System MUST require account name (organization or user) and authentication credentials as input
- **FR-011**: System MUST handle authentication errors and provide clear error messages
- **FR-012**: System MUST log repositories that cannot be scanned (due to permissions, errors, etc.)
- **FR-013**: System MUST continue scanning remaining repositories if individual repository scans fail
- **FR-014**: System MUST distinguish between direct dependencies and transitive (indirect) dependencies in the output
- **FR-015**: System MUST automatically detect whether the provided account is an organization or user account
- **FR-016**: System MUST handle dependencies that have missing or unknown license information
- **FR-017**: System MUST provide progress indication during long-running scans

### Key Entities

- **Account**: A GitHub account that can be either an organization or individual user; identified by account name
- **Organization**: A GitHub organization containing multiple repositories owned by the organization
- **User**: An individual GitHub user account with personal repositories
- **Repository**: A code repository within the organization; has a name, status (active/archived), and may contain dependency files
- **Dependency File**: A file that declares dependencies (e.g., package.json, requirements.txt); contains dependency declarations in ecosystem-specific format
- **Dependency**: A software package used by one or more repositories; has a name, version, license, and source ecosystem
- **Dependency Entry**: A unique combination of dependency name and version; may appear across multiple repositories
- **License**: The open source license type for a dependency (e.g., MIT, Apache-2.0, GPL-3.0); may be unknown for some dependencies
- **Scan Report**: The output spreadsheet containing all dependency entries with their metadata

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: System successfully scans organizations with up to 1000 repositories without manual intervention
- **SC-002**: System completes a scan of 100 repositories in under 30 minutes
- **SC-003**: System correctly identifies and deduplicates dependencies, with no duplicate entries for the same dependency-version combination in the output
- **SC-004**: System successfully identifies licenses for at least 90% of dependencies from major package registries
- **SC-005**: System operates within GitHub rate limits without being blocked or suspended
- **SC-006**: Generated spreadsheet is readable by standard spreadsheet applications (Excel, Google Sheets, LibreOffice)
- **SC-007**: Users can locate specific dependencies or licenses in the output spreadsheet within 1 minute
- **SC-008**: System completes scans with less than 5% failure rate for accessible repositories

## Assumptions

- GitHub provides two viable approaches for retrieving dependency data:
  1. **SBOM Export API**: REST endpoint (`GET /repos/{owner}/{repo}/dependency-graph/sbom`) that returns SPDX-formatted JSON with dependencies, versions, and licenses
  2. **GraphQL API**: Direct access to Dependency Graph with explicit direct/transitive relationship data
- The implementation will evaluate both approaches during planning to determine which is more efficient for bulk organization scanning
- GitHub's Dependency Graph distinguishes between direct and transitive dependencies
- GitHub API will be used to access organization and repository information
- Users will provide valid GitHub authentication credentials with appropriate permissions (including access to Dependency Graph data)
- Most dependencies will be from well-known package registries with license metadata available
- Active repositories are defined as non-archived repositories in GitHub
- Spreadsheet format will be Excel format (.xlsx) with multiple sheets, readable by common tools
- The tool will be run as a command-line program or script, not a web service
- Users have network connectivity to GitHub APIs
- License information is included in GitHub's dependency data (SBOM or GraphQL response)
- Scan results represent a point-in-time snapshot and do not require real-time updating
- Organizations being scanned are under the user's control or the user has appropriate permissions
- GitHub's Dependency Graph is enabled for the repositories being scanned

## Dependencies

- GitHub API access (either REST SBOM endpoint or GraphQL Dependency Graph API)
- GitHub REST API access for organization and repository queries
- GitHub authentication mechanism with appropriate scopes
- SPDX parser (if using SBOM approach) or GraphQL client (if using GraphQL approach)

## Technical Approach Considerations

Two viable approaches exist for retrieving dependency data from GitHub, both should be evaluated during planning:

### Approach A: SBOM Export API (REST)
**Endpoint**: `GET /repos/{owner}/{repo}/dependency-graph/sbom`

**Advantages**:
- Single REST call per repository returns complete dependency data
- SPDX JSON format is standardized and well-documented
- Includes versions and licenses in the response
- Simpler integration (standard REST endpoint)
- May be more efficient for bulk downloads (one call per repo)

**Considerations**:
- Requires parsing SPDX JSON format
- Need to verify if SBOM explicitly marks direct vs. transitive dependencies
- Need to understand SPDX relationship model for dependency types

### Approach B: GraphQL Dependency Graph API
**Endpoint**: GitHub GraphQL API

**Advantages**:
- Explicit `relationship` field distinguishing direct/transitive/unknown
- Can query multiple repositories in a single GraphQL request (batching)
- More flexible querying (select exactly what fields are needed)
- Well-documented direct/transitive dependency support

**Considerations**:
- Requires GraphQL client and query construction
- May require pagination for repositories with many dependencies
- Multiple round trips may be needed for large organizations

### Recommendation for Planning Phase

The planning phase should include:
1. Testing both approaches with sample repositories
2. Measuring API rate limit consumption for each approach
3. Comparing parsing complexity (SPDX vs. GraphQL responses)
4. Verifying that both approaches provide equivalent license information
5. Determining which approach is more efficient for scanning 100+ repositories

## Out of Scope

- Real-time monitoring of dependency changes over time
- Security vulnerability scanning or CVE detection
- Automatic remediation or updating of dependencies
- Analysis of code quality or technical debt beyond dependency inventory
- Cost analysis or pricing information for dependencies
- Dependency graph visualization
- Recommendations for dependency updates or alternatives
- Integration with project management or ticketing systems
- Multi-organization scanning in a single execution
- Historical tracking of how dependencies change over time
