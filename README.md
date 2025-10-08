# get-dependencies

GitHub account dependency scanner and inventory tool.

## Features

- Scan all repositories in a GitHub account (organization or user)
- Auto-detect account type (user vs organization)
- Extract direct and transitive dependencies using GitHub's SBOM API
- Generate Excel reports with dependency details, versions, and licenses
- Track which repositories use each dependency
- Automatic rate limit handling
- Concurrent scanning for faster execution

## Installation

```bash
# Clone repository
git clone https://github.com/your-org/get-dependencies.git
cd get-dependencies

# Install dependencies
pip install -r requirements.txt
```

## Quick Start

```bash
# Set your GitHub token
export GITHUB_TOKEN="your_github_token_here"

# Scan an organization
python3 -m get_dependencies.cli my-organization

# Scan a user account
python3 -m get_dependencies.cli my-username

# Or with custom output path
python3 -m get_dependencies.cli my-account --output my-report.xlsx
```

## Authentication

Create a GitHub Personal Access Token with the following permissions:
- `repo` (all)
- `read:org`

Set the token as an environment variable:
```bash
export GITHUB_TOKEN="ghp_your_token_here"
```

## Output

The tool generates an Excel file with four sheets:

1. **Summary**: Scan statistics and overview
2. **Direct Dependencies**: Dependencies directly used by repositories
3. **Transitive Dependencies**: Dependencies pulled in by other dependencies
4. **Errors**: Any repositories that failed to scan

Each dependency row shows:
- Package name and version
- Ecosystem (npm, pypi, maven, etc.)
- License information
- Number of repositories using it
- List of repositories

## Usage

```
usage: get-dependencies [-h] [--token TOKEN] [--output OUTPUT]
                        [--concurrency CONCURRENCY] [--verbose] [--quiet]
                        [--version]
                        account

Scan GitHub account (user or organization) for dependency inventory

positional arguments:
  account               GitHub account name to scan (user or organization)

options:
  -h, --help            show this help message and exit
  --token TOKEN         GitHub authentication token (or set GITHUB_TOKEN env var)
  --output OUTPUT, -o OUTPUT
                        Output file path (default: {account}-dependencies-{date}.xlsx)
  --concurrency CONCURRENCY
                        Number of concurrent repository scans (default: 10)
  --verbose, -v         Enable verbose logging
  --quiet, -q           Suppress progress output, show only errors
  --version             show program's version number and exit
```

## Development

```bash
# Install development dependencies
pip install -r requirements-dev.txt

# Run tests
PYTHONPATH=src python3 -m pytest

# Run tests with coverage
PYTHONPATH=src python3 -m pytest --cov=get_dependencies

# Format code
black src/ tests/

# Lint code
ruff check src/ tests/

# Type check
mypy src/
```

## Requirements

- Python 3.11+
- GitHub authentication token
- Organization must have dependency graph enabled on repositories

## License

MIT
