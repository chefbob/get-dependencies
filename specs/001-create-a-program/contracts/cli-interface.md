# CLI Interface Contract

**Feature**: 001-create-a-program
**Date**: 2025-10-08
**Purpose**: Define command-line interface for the dependency scanner

## Overview

This document specifies the command-line interface for the `get-dependencies` tool.

---

## Command Structure

```bash
get-dependencies [OPTIONS] ORGANIZATION
```

---

## Arguments

### Positional Arguments

| Argument | Type | Required | Description |
|----------|------|----------|-------------|
| `ORGANIZATION` | string | Yes | GitHub organization name to scan |

---

## Options

### Authentication

| Option | Type | Default | Description |
|--------|------|---------|-------------|
| `--token` | string | `$GITHUB_TOKEN` | GitHub authentication token (PAT or App token) |
| `--github-app-id` | integer | None | GitHub App ID (alternative to token) |
| `--github-app-key` | filepath | None | Path to GitHub App private key file |

### Output

| Option | Type | Default | Description |
|--------|------|---------|-------------|
| `--output` | filepath | `{org}-dependencies-{date}.xlsx` | Output Excel file path |
| `--format` | choice | `excel` | Output format: `excel`, `json`, `csv` |
| `--no-transitive` | flag | False | Exclude transitive dependencies from output |

### Scanning

| Option | Type | Default | Description |
|--------|------|---------|-------------|
| `--include-archived` | flag | False | Include archived repositories |
| `--concurrency` | integer | `10` | Number of concurrent repository scans |
| `--max-repos` | integer | None | Maximum number of repositories to scan (for testing) |

### Progress & Logging

| Option | Type | Default | Description |
|--------|------|---------|-------------|
| `--verbose` | flag | False | Enable verbose logging |
| `--quiet` | flag | False | Suppress progress output |
| `--log-file` | filepath | None | Write logs to file |

---

## Usage Examples

### Basic Usage

Scan organization using environment variable for token:

```bash
export GITHUB_TOKEN="ghp_abc123..."
get-dependencies my-organization
```

### With Explicit Token

```bash
get-dependencies my-organization --token ghp_abc123...
```

### GitHub App Authentication

```bash
get-dependencies my-organization \
  --github-app-id 123456 \
  --github-app-key /path/to/private-key.pem
```

### Custom Output Path

```bash
get-dependencies my-organization --output ./reports/deps-2025-10-08.xlsx
```

### JSON Output

```bash
get-dependencies my-organization --format json --output deps.json
```

### Include Archived Repositories

```bash
get-dependencies my-organization --include-archived
```

### Only Direct Dependencies

```bash
get-dependencies my-organization --no-transitive
```

### Testing with Limited Repos

```bash
get-dependencies my-organization --max-repos 10 --verbose
```

### Quiet Mode for CI/CD

```bash
get-dependencies my-organization --quiet --log-file scan.log
```

---

## Output Behavior

### Excel Format (Default)

Generates `.xlsx` file with sheets:
1. **Direct Dependencies**: All direct dependencies with usage counts
2. **Transitive Dependencies**: All transitive dependencies with usage counts
3. **Summary**: Scan statistics and metadata
4. **Errors**: Failed repositories (if any)

### JSON Format

```json
{
  "organization": "my-organization",
  "scan_timestamp": "2025-10-08T12:00:00Z",
  "total_repositories": 150,
  "scanned_repositories": 148,
  "unique_direct_count": 245,
  "unique_transitive_count": 1203,
  "direct_dependencies": [
    {
      "name": "requests",
      "version": "2.31.0",
      "ecosystem": "pip",
      "license": "Apache-2.0",
      "used_by": ["repo1", "repo2"],
      "usage_count": 2
    }
  ],
  "transitive_dependencies": [...],
  "failed_repositories": [...]
}
```

### CSV Format

Generates two CSV files:
- `{org}-direct-dependencies-{date}.csv`
- `{org}-transitive-dependencies-{date}.csv`

---

## Exit Codes

| Code | Meaning | Description |
|------|---------|-------------|
| `0` | Success | Scan completed successfully |
| `1` | General Error | Unexpected error occurred |
| `2` | Authentication Error | Invalid or missing GitHub token |
| `3` | Organization Not Found | Organization does not exist or no access |
| `4` | Rate Limit Exceeded | GitHub API rate limit hit (should not happen with throttling) |
| `5` | No Repositories Scanned | All repositories failed to scan |
| `10` | Invalid Arguments | Invalid command-line arguments |

---

## Progress Output

### Standard Progress (Default)

```
Scanning my-organization...
Found 150 repositories (143 active, 7 archived)

Progress: [===================>          ] 65% (98/150 repos)
Scanned: example-repo (45 dependencies)
Rate limit: 14,200/15,000 remaining

Scan complete!
- Scanned: 148 repositories
- Failed: 2 repositories
- Direct dependencies: 245 unique
- Transitive dependencies: 1,203 unique

Output written to: my-organization-dependencies-2025-10-08.xlsx
```

### Verbose Mode (`--verbose`)

```
[2025-10-08 12:00:00] INFO: Authenticating with GitHub...
[2025-10-08 12:00:01] INFO: Authentication successful (GitHub App: my-app)
[2025-10-08 12:00:01] INFO: Fetching repositories for organization: my-organization
[2025-10-08 12:00:02] INFO: Found 150 repositories
[2025-10-08 12:00:02] INFO: Filtering out 7 archived repositories
[2025-10-08 12:00:02] INFO: Starting scan of 143 active repositories

[2025-10-08 12:00:03] DEBUG: Fetching SBOM for my-organization/repo1
[2025-10-08 12:00:04] DEBUG: Parsed 32 dependencies from my-organization/repo1 (15 direct, 17 transitive)
[2025-10-08 12:00:05] DEBUG: Fetching SBOM for my-organization/repo2
...

[2025-10-08 12:15:30] INFO: Scan complete
[2025-10-08 12:15:30] INFO: Aggregating dependencies...
[2025-10-08 12:15:31] INFO: Generating Excel report...
[2025-10-08 12:15:32] INFO: Output written to: my-organization-dependencies-2025-10-08.xlsx
```

### Quiet Mode (`--quiet`)

No output except errors. Suitable for CI/CD pipelines.

```bash
# Success: no output, exit code 0
get-dependencies my-org --quiet

# Error: only error message, exit code > 0
Error: Organization 'my-org' not found
```

---

## Error Messages

### Authentication Errors

```
Error: GitHub authentication failed
  Missing GITHUB_TOKEN environment variable or --token option

  Please provide authentication via:
    1. GITHUB_TOKEN environment variable
    2. --token option
    3. GitHub App credentials (--github-app-id and --github-app-key)

Exit code: 2
```

### Organization Not Found

```
Error: Organization 'my-org' not found or insufficient permissions

  Possible causes:
    - Organization does not exist
    - Token does not have access to organization
    - Organization name is misspelled

  Required permissions:
    - repo:read (for public and private repos)
    - org:read (for organization metadata)

Exit code: 3
```

### Rate Limit Exceeded (Unlikely)

```
Warning: Approaching GitHub API rate limit
  Remaining: 500/15,000 requests
  Reset time: 2025-10-08 13:00:00 UTC

  Throttling requests to avoid rate limit...
```

### Repository Scan Failures

```
Warning: Some repositories failed to scan

Failed repositories:
  - my-org/private-repo: Permission denied
  - my-org/old-repo: Dependency graph not enabled

Scan will continue with remaining repositories.
```

---

## Environment Variables

| Variable | Description | Example |
|----------|-------------|---------|
| `GITHUB_TOKEN` | GitHub authentication token | `ghp_abc123...` |
| `GITHUB_API_URL` | Custom GitHub API URL (for Enterprise) | `https://github.enterprise.com/api/v3` |
| `GITHUB_APP_ID` | GitHub App ID (alternative to command-line option) | `123456` |
| `GITHUB_APP_KEY_PATH` | Path to GitHub App private key | `/secrets/app-key.pem` |

---

## Configuration File

Optional: Support `.get-dependencies.yml` for default settings:

```yaml
# .get-dependencies.yml
defaults:
  include_archived: false
  concurrency: 10
  output_format: excel

authentication:
  github_app_id: 123456
  github_app_key_path: /path/to/key.pem

output:
  directory: ./dependency-reports
  filename_template: "{org}-deps-{date}.xlsx"
```

---

## GitHub Actions Integration

### Example Workflow Usage

```yaml
name: Weekly Dependency Scan

on:
  schedule:
    - cron: '0 0 * * 0'  # Every Sunday at midnight
  workflow_dispatch:

jobs:
  scan-dependencies:
    runs-on: ubuntu-latest

    steps:
      - name: Checkout
        uses: actions/checkout@v4

      - name: Set up Python
        uses: actions/setup-python@v5
        with:
          python-version: '3.11'

      - name: Install dependencies
        run: pip install get-dependencies

      - name: Generate GitHub App Token
        id: app-token
        uses: actions/create-github-app-token@v1
        with:
          app-id: ${{ secrets.APP_ID }}
          private-key: ${{ secrets.APP_PRIVATE_KEY }}

      - name: Scan dependencies
        run: |
          get-dependencies ${{ github.repository_owner }} \
            --token ${{ steps.app-token.outputs.token }} \
            --output ./dependency-report.xlsx

      - name: Upload report
        uses: actions/upload-artifact@v4
        with:
          name: dependency-report
          path: ./dependency-report.xlsx
```

---

## Testing

### Mock Mode (for testing)

```bash
get-dependencies my-organization --mock --max-repos 5
```

Uses fixture data instead of real GitHub API calls.

---

## Help Output

```bash
get-dependencies --help
```

```
Usage: get-dependencies [OPTIONS] ORGANIZATION

  Scan all GitHub repositories in an organization and generate a
  comprehensive dependency inventory with versions and licenses.

Arguments:
  ORGANIZATION  GitHub organization name to scan  [required]

Authentication Options:
  --token TEXT              GitHub authentication token [env: GITHUB_TOKEN]
  --github-app-id INTEGER   GitHub App ID
  --github-app-key PATH     Path to GitHub App private key

Output Options:
  --output PATH             Output file path [default: {org}-dependencies-{date}.xlsx]
  --format [excel|json|csv] Output format [default: excel]
  --no-transitive           Exclude transitive dependencies

Scanning Options:
  --include-archived        Include archived repositories
  --concurrency INTEGER     Number of concurrent scans [default: 10]
  --max-repos INTEGER       Maximum repositories to scan (for testing)

Progress & Logging:
  --verbose                 Enable verbose logging
  --quiet                   Suppress progress output
  --log-file PATH           Write logs to file

Other Options:
  --version                 Show version and exit
  --help                    Show this help message and exit

Examples:
  get-dependencies my-organization
  get-dependencies my-organization --output ./reports/deps.xlsx
  get-dependencies my-organization --format json --no-transitive

For more information: https://github.com/my-org/get-dependencies
```

---

## Version Output

```bash
get-dependencies --version
```

```
get-dependencies version 1.0.0
Python 3.11.5
```

---

## Notes

- All timestamps in output use ISO 8601 format (UTC)
- File paths support both absolute and relative paths
- Default output filename includes current date for easy tracking
- Progress bar updates every second or after each repository scan
- Logs include timestamps and severity levels (DEBUG, INFO, WARNING, ERROR)
