# Changelog

All notable changes to this project will be documented in this file.

## [Unreleased]

### Fixed
- **Improved rate limiting** - Now enforced on every GitHub API call instead of once per repository
  - Added rate limit checking before and after each API request
  - GitHubClient._make_request() now handles rate limiting automatically
  - LicenseFetcher._make_github_request() now handles rate limiting for license fetches
  - Prevents rate limit exhaustion even with high concurrency settings

- **Added retry logic for server errors** - Automatically retry failed requests
  - 500-level errors (500, 502, 503, 504) now retry up to 3 times with 10-second pauses
  - Network errors retry with exponential backoff (capped at 10 seconds)
  - Applies to all GitHub API calls in GitHubClient and LicenseFetcher
  - Error classification updated to recognize "server_error" type

### Changed
- GitHubClient now accepts optional `rate_limiter` parameter
- LicenseFetcher now accepts optional `rate_limiter` parameter
- SBOMParser now accepts optional `rate_limiter` parameter and passes it to LicenseFetcher
- fetch_sbom() simplified - retry logic now handled by _make_request()
- README updated to include `PYTHONPATH=src` in all usage examples
- README updated to document the `--detailed` flag

## [0.1.0] - 2025-10-08

### Added
- Initial MVP implementation with full organization scanning support
- User account support - scan individual GitHub user repositories
- Auto-detection of account type (organization vs user)
- SBOM-based dependency extraction (SPDX 2.3)
- Direct and transitive dependency separation
- Excel export with 4 sheets (Summary, Direct Dependencies, Transitive Dependencies, Errors)
- Automatic rate limit handling and throttling
- Concurrent repository scanning (configurable concurrency)
- Comprehensive error handling and logging
- CLI interface with verbose and quiet modes
- Support for all GitHub-supported package ecosystems

### Technical Details
- Python 3.11+ required
- Dependencies: requests, openpyxl, python-dotenv
- 47 unit tests passing
- TDD approach with comprehensive test coverage

### Known Limitations
- Progress tracking not yet implemented (Phase 4)
- License risk highlighting not yet implemented (Phase 5)
- CSV/JSON export formats not yet implemented (Phase 6)
- GitHub Actions automation workflow not yet created (Phase 7)

## API Compatibility

### GitHubClient
- `list_repositories(account, account_type=None)` - Unified interface (new)
- `list_organization_repositories(org)` - Deprecated, use list_repositories()
- `detect_account_type(account)` - Auto-detect user vs org (new)

### RepositoryScanner
- `scan_account(account)` - Unified interface (new)
- `scan_organization(org)` - Deprecated, use scan_account()

### Backward Compatibility
All deprecated methods still work and delegate to new unified methods. No breaking changes.
