# get-dependencies

GitHub account dependency scanner and inventory tool.

## Features

- Scan all repositories in a GitHub account (organization or user)
- Auto-detect account type (user vs organization)
- Extract direct and transitive dependencies using GitHub's SBOM API
- Enrich license information from package registries and GitHub repositories
- Support for multiple ecosystems: npm, PyPI, Maven, NuGet, RubyGems, Cargo, Go, and GitHub Actions
- Generate Excel reports with dependency details, versions, and licenses
- Track which repositories use each dependency
- Automatic rate limit handling
- Concurrent scanning for faster execution

## Requirements

- Python 3.11 or higher
- A GitHub Personal Access Token
- Internet connection

## Step-by-Step Installation Guide

### Step 1: Check Python Version

First, verify you have Python 3.11 or higher installed:

```bash
python3 --version
```

If you don't have Python 3.11+, download it from [python.org](https://www.python.org/downloads/).

### Step 2: Clone or Download the Repository

```bash
# Clone the repository
git clone https://github.com/chefbob/get-dependencies.git
cd get-dependencies
```

Or download the ZIP file from GitHub and extract it, then navigate to that directory in your terminal.

### Step 3: Create a Virtual Environment

Creating a virtual environment keeps the dependencies isolated from your system Python:

**On macOS/Linux:**
```bash
python3 -m venv venv
source venv/bin/activate
```

**On Windows:**
```bash
python -m venv venv
venv\Scripts\activate
```

You should see `(venv)` appear at the start of your command prompt, indicating the virtual environment is active.

### Step 4: Install Dependencies

With the virtual environment activated, install the required packages:

```bash
pip install -r requirements.txt
```

This will install:
- `requests` - for making API calls
- `openpyxl` - for creating Excel files
- `python-dotenv` - for loading environment variables

### Step 5: Create a GitHub Personal Access Token

1. Go to [GitHub Settings > Developer settings > Personal access tokens > Tokens (classic)](https://github.com/settings/tokens)
2. Click "Generate new token" → "Generate new token (classic)"
3. Give it a descriptive name (e.g., "dependency-scanner")
4. Select the following scopes:
   - ✅ `repo` (all repo permissions)
   - ✅ `read:org` (read organization data)
5. Click "Generate token" at the bottom
6. **Copy the token** - you won't be able to see it again!

### Step 6: Set Up Your GitHub Token

**Option A: Using environment variable (recommended for single use):**

**On macOS/Linux:**
```bash
export GITHUB_TOKEN="ghp_your_token_here"
```

**On Windows:**
```bash
set GITHUB_TOKEN=ghp_your_token_here
```

**Option B: Using .env file (recommended for repeated use):**

Create a file named `.env` in the project directory:
```bash
echo "GITHUB_TOKEN=ghp_your_token_here" > .env
```

Replace `ghp_your_token_here` with your actual token.

## Usage

### Basic Usage

Scan a GitHub account (organization or user):

```bash
PYTHONPATH=src python3 -m get_dependencies.cli ACCOUNT_NAME
```

Replace `ACCOUNT_NAME` with the GitHub username or organization name you want to scan.

**Example:**
```bash
PYTHONPATH=src python3 -m get_dependencies.cli microsoft
```

This will create a file named `microsoft-dependencies-2025-10-08.xlsx` (with today's date).

**Note:** The `PYTHONPATH=src` prefix is required to ensure Python can find the module. If you prefer not to use this prefix, you can install the package in development mode: `pip install -e .`

### Specify Output File

```bash
PYTHONPATH=src python3 -m get_dependencies.cli ACCOUNT_NAME --output my-report.xlsx
```

### Pass Token via Command Line

If you haven't set the environment variable:

```bash
PYTHONPATH=src python3 -m get_dependencies.cli ACCOUNT_NAME --token ghp_your_token_here
```

### Adjust Concurrency

Control how many repositories are scanned simultaneously (default is 10):

```bash
PYTHONPATH=src python3 -m get_dependencies.cli ACCOUNT_NAME --concurrency 5
```

### Verbose Output

See detailed logging information:

```bash
PYTHONPATH=src python3 -m get_dependencies.cli ACCOUNT_NAME --verbose
```

### Quiet Mode

Show only errors:

```bash
PYTHONPATH=src python3 -m get_dependencies.cli ACCOUNT_NAME --quiet
```

### Detailed Output

Include all columns in the Excel output (version, ecosystem, usage count, repositories):

```bash
PYTHONPATH=src python3 -m get_dependencies.cli ACCOUNT_NAME --detailed
```

By default, the output includes simplified columns. Use the `--detailed` (or `-d`) flag to include all available information.

## Understanding the Output

The tool generates an Excel file with four sheets:

### 1. Summary Sheet
- Organization/account name
- Scan date and time
- Total repositories scanned
- Success/failure statistics
- Total unique dependencies

### 2. Direct Dependencies Sheet
- **Package Name**: Name of the dependency
- **Version**: Version number (or "unknown" if not specified)
- **Ecosystem**: npm, pypi, githubactions, maven, etc.
- **License**: SPDX license identifier (e.g., MIT, Apache-2.0, BSD-3-Clause)
- **Used By (Count)**: Number of repositories using this dependency
- **Repositories**: Comma-separated list of repositories

### 3. Transitive Dependencies Sheet
Same format as Direct Dependencies, but for dependencies that are pulled in indirectly by other dependencies.

### 4. Errors Sheet (if any failures occurred)
- Repository name
- Error type (e.g., "not_found", "no_sbom")
- Error message
- Timestamp

## Supported Ecosystems

The tool automatically detects and enriches license information for:

- **npm** - Node.js/JavaScript packages
- **pypi** - Python packages
- **maven** - Java packages
- **nuget** - .NET packages
- **gem** - Ruby packages
- **cargo** - Rust packages
- **go** - Go modules
- **githubactions** - GitHub Actions workflows

## License Information

The tool enriches license information using multiple sources:
1. GitHub SBOM (Software Bill of Materials)
2. Package registry APIs (npm, PyPI, etc.)
3. GitHub repository license detection
4. LICENSE file parsing for dual-licensed packages

## Troubleshooting

### "ModuleNotFoundError: No module named 'get_dependencies'"

Make sure you:
1. Are running the command from the project root directory
2. Have your virtual environment activated
3. Include `PYTHONPATH=src` before the command, or install the package with `pip install -e .`

### "GitHub token is required"

Set the `GITHUB_TOKEN` environment variable or use the `--token` flag.

### "Repository not found" or "404" errors

Some repositories may:
- Be private (token needs appropriate access)
- Not have dependency graph enabled
- Not have any dependencies
- Be archived or deleted

These are normal and will be listed in the Errors sheet.

### Rate limit warnings

If you're scanning a large organization, you might hit GitHub's rate limits. The tool will automatically wait and retry. You can:
- Reduce concurrency: `--concurrency 5`
- Wait for rate limits to reset (they reset hourly)

## Deactivating the Virtual Environment

When you're done, deactivate the virtual environment:

```bash
deactivate
```

## Full Command Reference

```
PYTHONPATH=src python3 -m get_dependencies.cli [-h] [--token TOKEN] [--output OUTPUT]
                                                [--concurrency CONCURRENCY] [--verbose]
                                                [--quiet] [--detailed] [--version]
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
  --detailed, -d        Include all columns in Excel output (version, ecosystem, usage count, repositories)
  --version             show program's version number and exit
```

## Development

If you want to contribute or modify the code:

### Install Development Dependencies

```bash
pip install -r requirements-dev.txt
```

### Run Tests

```bash
PYTHONPATH=src python3 -m pytest
```

### Run Tests with Coverage

```bash
PYTHONPATH=src python3 -m pytest --cov=get_dependencies
```

### Format Code

```bash
black src/ tests/
```

### Lint Code

```bash
ruff check src/ tests/
```

### Type Check

```bash
mypy src/
```

## License

MIT

## Support

For issues, questions, or contributions, please visit:
https://github.com/chefbob/get-dependencies
