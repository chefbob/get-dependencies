# Quickstart Guide: Organization Dependency Scanner

**Feature**: 001-create-a-program
**Date**: 2025-10-08
**Audience**: Developers implementing the tool

## Overview

This guide helps developers get started implementing and using the Organization Dependency Inventory System.

---

## Prerequisites

- Python 3.11 or higher
- GitHub organization access
- GitHub authentication (PAT or GitHub App)
- Git for version control

---

## Installation

### For Development

```bash
# Clone the repository
git clone https://github.com/your-org/get-dependencies.git
cd get-dependencies

# Create virtual environment
python3.11 -m venv .venv
source .venv/bin/activate  # On Windows: .venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Install in development mode
pip install -e .

# Verify installation
get-dependencies --version
```

**Dependencies** (`requirements.txt`):
```
requests>=2.31.0
openpyxl>=3.1.0
python-dotenv>=1.0.0
```

**Dev Dependencies** (`requirements-dev.txt`):
```
pytest>=7.4.0
pytest-mock>=3.12.0
pytest-cov>=4.1.0
black>=23.0.0
ruff>=0.1.0
mypy>=1.0.0
```

### For End Users

```bash
# Install from PyPI (once published)
pip install get-dependencies

# Or install from source
pip install git+https://github.com/your-org/get-dependencies.git
```

---

## Authentication Setup

### Option 1: Personal Access Token (Quick Start)

1. **Generate PAT**:
   - Go to GitHub Settings → Developer settings → Personal access tokens → Tokens (classic)
   - Click "Generate new token (classic)"
   - Select scopes: `repo` (all), `read:org`
   - Generate token and copy it

2. **Set environment variable**:
   ```bash
   export GITHUB_TOKEN="ghp_your_token_here"
   ```

3. **Test authentication**:
   ```bash
   get-dependencies --help
   ```

### Option 2: GitHub App (Recommended for Production)

1. **Create GitHub App**:
   - Go to Organization Settings → Developer settings → GitHub Apps
   - Click "New GitHub App"
   - Name: "Dependency Scanner"
   - Homepage URL: Your repository URL
   - Uncheck "Webhook"
   - Repository permissions:
     - Contents: Read-only
     - Metadata: Read-only
   - Organization permissions:
     - Members: Read-only
   - Click "Create GitHub App"

2. **Generate private key**:
   - In your app settings, click "Generate a private key"
   - Save the downloaded `.pem` file securely

3. **Install app on organization**:
   - Go to app settings → Install App
   - Select your organization
   - Choose "All repositories" or specific repos

4. **Configure authentication**:
   ```bash
   export GITHUB_APP_ID="123456"
   export GITHUB_APP_KEY_PATH="/path/to/private-key.pem"
   ```

---

## Quick Start Usage

### 1. Basic Scan

Scan an organization and generate an Excel report:

```bash
export GITHUB_TOKEN="your_token"
get-dependencies my-organization
```

Output: `my-organization-dependencies-2025-10-08.xlsx`

### 2. Custom Output Location

```bash
get-dependencies my-organization --output ./reports/dependencies.xlsx
```

### 3. JSON Format

```bash
get-dependencies my-organization --format json --output deps.json
```

### 4. Test with Limited Repositories

```bash
get-dependencies my-organization --max-repos 10 --verbose
```

### 5. Include Archived Repositories

```bash
get-dependencies my-organization --include-archived
```

---

## GitHub Actions Setup

### Weekly Automated Scan

1. **Create secrets in your repository**:
   - `APP_ID`: GitHub App ID
   - `APP_PRIVATE_KEY`: Contents of the private key `.pem` file

2. **Create workflow file** (`.github/workflows/dependency-scan.yml`):

```yaml
name: Weekly Dependency Scan

on:
  schedule:
    # Every Sunday at midnight UTC
    - cron: '0 0 * * 0'
  workflow_dispatch:  # Allow manual trigger

permissions:
  contents: read

jobs:
  scan-dependencies:
    runs-on: ubuntu-latest

    steps:
      - name: Checkout repository
        uses: actions/checkout@v4

      - name: Set up Python
        uses: actions/setup-python@v5
        with:
          python-version: '3.11'
          cache: 'pip'

      - name: Install get-dependencies
        run: |
          pip install get-dependencies

      - name: Generate GitHub App Token
        id: app-token
        uses: actions/create-github-app-token@v1
        with:
          app-id: ${{ secrets.APP_ID }}
          private-key: ${{ secrets.APP_PRIVATE_KEY }}
          owner: ${{ github.repository_owner }}

      - name: Scan organization dependencies
        run: |
          get-dependencies ${{ github.repository_owner }} \
            --token ${{ steps.app-token.outputs.token }} \
            --output dependency-report.xlsx \
            --log-file scan.log

      - name: Upload dependency report
        uses: actions/upload-artifact@v4
        with:
          name: dependency-report-${{ github.run_number }}
          path: |
            dependency-report.xlsx
            scan.log
          retention-days: 90

      - name: Upload to repository (optional)
        if: success()
        run: |
          git config user.name "github-actions[bot]"
          git config user.email "github-actions[bot]@users.noreply.github.com"
          mkdir -p reports
          mv dependency-report.xlsx reports/dependency-report-$(date +%Y-%m-%d).xlsx
          git add reports/
          git commit -m "Add dependency report for $(date +%Y-%m-%d)"
          git push
```

3. **Trigger workflow**:
   - Manually: Go to Actions → Weekly Dependency Scan → Run workflow
   - Automatically: Runs every Sunday at midnight UTC

---

## Development Workflow

### Project Structure

```
get-dependencies/
├── src/get_dependencies/
│   ├── __init__.py
│   ├── cli.py
│   ├── github_client.py
│   ├── sbom_parser.py
│   ├── repository_scanner.py
│   ├── dependency_aggregator.py
│   ├── excel_exporter.py
│   ├── rate_limiter.py
│   └── models.py
├── tests/
│   ├── unit/
│   ├── integration/
│   └── fixtures/
├── .github/workflows/
├── pyproject.toml
├── README.md
└── .env.example
```

### Running Tests

```bash
# Run all tests
pytest

# Run with coverage
pytest --cov=get_dependencies --cov-report=html

# Run specific test file
pytest tests/unit/test_sbom_parser.py

# Run with verbose output
pytest -v

# Run integration tests only
pytest tests/integration/
```

### Code Quality

```bash
# Format code
black src/ tests/

# Lint code
ruff check src/ tests/

# Type checking
mypy src/

# Run all checks
black src/ tests/ && ruff check src/ tests/ && mypy src/ && pytest
```

### Building the Package

```bash
# Build distribution
python -m build

# Install locally
pip install -e .

# Verify installation
get-dependencies --version
```

---

## Implementation Phases

### Phase 1: Core Infrastructure

1. **Set up project structure**
   ```bash
   mkdir -p src/get_dependencies tests/unit tests/integration tests/fixtures
   ```

2. **Create data models** (`models.py`)
   - `Repository`, `Dependency`, `License`, `ScanResult`

3. **Implement GitHub client** (`github_client.py`)
   - Authentication handling
   - Repository listing
   - SBOM fetching
   - Rate limit checking

4. **Write unit tests**
   - Mock GitHub API responses
   - Test data model validation

### Phase 2: SBOM Parsing

1. **Implement SBOM parser** (`sbom_parser.py`)
   - Manual JSON parsing using standard library
   - Parse `packages[]` array from SBOM
   - Parse `relationships[]` to determine direct vs transitive
   - Extract ecosystem from PURL in `externalRefs`
   - Handle NOASSERTION and missing license fields

2. **Add test fixtures**
   - Sample SBOM JSON files (various ecosystems)
   - Edge cases: missing licenses, no PURL, empty relationships
   - Real GitHub SBOM responses

3. **Write parser tests**
   - Test direct vs transitive detection logic
   - Test license extraction and NOASSERTION handling
   - Test PURL ecosystem parsing
   - Test edge cases (missing fields, malformed data)

### Phase 3: Scanning Logic

1. **Implement repository scanner** (`repository_scanner.py`)
   - Fetch all org repositories
   - Filter active/archived
   - Concurrent SBOM fetching
   - Error handling and retry logic

2. **Implement aggregator** (`dependency_aggregator.py`)
   - Deduplicate dependencies
   - Track repository usage
   - Build `ScanResult`

3. **Write integration tests**
   - End-to-end scanning with mocks
   - Concurrency testing
   - Error handling scenarios

### Phase 4: Export & CLI

1. **Implement Excel exporter** (`excel_exporter.py`)
   - Multi-sheet workbook generation
   - Formatting and styling
   - Summary statistics

2. **Implement CLI** (`cli.py`)
   - Argument parsing
   - Progress reporting
   - Logging configuration

3. **Write CLI tests**
   - Test argument validation
   - Test output formats
   - Test error messages

### Phase 5: Polish & Documentation

1. **Add rate limiting** (`rate_limiter.py`)
   - Monitor API usage
   - Automatic throttling
   - Pause/resume logic

2. **Write documentation**
   - README with examples
   - API documentation
   - Contribution guide

3. **GitHub Actions workflow**
   - Weekly automated scan
   - Artifact upload
   - Notification on failure

---

## Example: Manual Testing

```bash
# 1. Set up environment
export GITHUB_TOKEN="your_token"

# 2. Test authentication
curl -H "Authorization: Bearer $GITHUB_TOKEN" \
  https://api.github.com/user

# 3. Test rate limit check
curl -H "Authorization: Bearer $GITHUB_TOKEN" \
  https://api.github.com/rate_limit

# 4. Test SBOM fetch for single repo
curl -H "Authorization: Bearer $GITHUB_TOKEN" \
  -H "Accept: application/vnd.github+json" \
  https://api.github.com/repos/OWNER/REPO/dependency-graph/sbom

# 5. Run tool on test organization
get-dependencies test-org --max-repos 5 --verbose

# 6. Inspect output
open test-org-dependencies-*.xlsx
```

---

## Troubleshooting

### Issue: "Authentication failed"

**Solution**: Verify token is set and valid
```bash
echo $GITHUB_TOKEN
curl -H "Authorization: Bearer $GITHUB_TOKEN" https://api.github.com/user
```

### Issue: "Organization not found"

**Solution**: Check organization name and token permissions
```bash
# List organizations you have access to
curl -H "Authorization: Bearer $GITHUB_TOKEN" \
  https://api.github.com/user/orgs
```

### Issue: "Dependency graph not enabled"

**Solution**: Enable dependency graph for repositories
- Go to repository Settings → Code security → Dependency graph
- Check "Enable dependency graph"

### Issue: "Rate limit exceeded"

**Solution**: Use GitHub App authentication for 15k/hour limit
```bash
# Check current rate limit
curl -H "Authorization: Bearer $GITHUB_TOKEN" \
  https://api.github.com/rate_limit
```

### Issue: "SBOM returns 503"

**Solution**: SBOM generation in progress, retry after a few seconds
- The tool should handle this automatically with retry logic

---

## Configuration Tips

### For Large Organizations (1000+ repos)

```bash
# Increase concurrency for faster scanning
get-dependencies large-org --concurrency 20

# Use GitHub App for better rate limits
export GITHUB_APP_ID="123456"
export GITHUB_APP_KEY_PATH="/path/to/key.pem"
```

### For CI/CD Pipelines

```bash
# Quiet mode with log file
get-dependencies my-org --quiet --log-file /tmp/scan.log

# Check exit code
if [ $? -eq 0 ]; then
  echo "Scan successful"
else
  echo "Scan failed"
  exit 1
fi
```

### For Testing

```bash
# Use mock mode (if implemented)
get-dependencies test-org --mock --max-repos 10

# Verbose logging for debugging
get-dependencies test-org --verbose --log-file debug.log
```

---

## Next Steps

1. **Read the full specification**: See `spec.md` for requirements
2. **Review the data model**: See `data-model.md` for entity details
3. **Check API contracts**: See `contracts/` for GitHub API details
4. **Start implementing**: Follow the phases outlined above
5. **Write tests first**: TDD approach ensures quality

---

## Resources

- **Feature Spec**: [spec.md](./spec.md)
- **Implementation Plan**: [plan.md](./plan.md)
- **Research**: [research.md](./research.md)
- **Data Model**: [data-model.md](./data-model.md)
- **API Contracts**: [contracts/github-api.md](./contracts/github-api.md)
- **GitHub Docs**: [GitHub REST API](https://docs.github.com/en/rest)
- **SPDX Spec**: [SPDX 2.3](https://spdx.github.io/spdx-spec/v2.3/)

---

## Support

For questions or issues during implementation:
1. Review the specification documents
2. Check the contracts for API details
3. Consult the research findings for technical decisions
4. Open an issue in the repository
