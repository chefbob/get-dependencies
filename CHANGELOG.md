# Changelog

All notable changes to this project will be documented in this file.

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
