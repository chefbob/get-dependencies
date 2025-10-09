"""Command-line interface for dependency scanner."""

import argparse
import logging
import os
import sys
from datetime import datetime
from pathlib import Path

from dotenv import load_dotenv

from get_dependencies.excel_exporter import ExcelExporter
from get_dependencies.github_client import GitHubClient
from get_dependencies.rate_limiter import RateLimiter
from get_dependencies.repository_scanner import RepositoryScanner

# Load environment variables
load_dotenv()


def setup_logging(verbose: bool = False, quiet: bool = False) -> None:
    """Configure logging.

    Args:
        verbose: Enable debug logging
        quiet: Show only warnings and errors
    """
    if quiet:
        level = logging.WARNING
    elif verbose:
        level = logging.DEBUG
    else:
        level = logging.INFO

    logging.basicConfig(
        format="[%(asctime)s] %(levelname)s: %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
        level=level,
    )


def main() -> int:
    """Main CLI entry point.

    Returns:
        Exit code (0=success, 1=error, 2=auth error, 3=not found)
    """
    parser = argparse.ArgumentParser(
        description="Scan GitHub account (user or organization) for dependency inventory",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Scan organization with token from environment
  export GITHUB_TOKEN="your_token"
  get-dependencies my-organization

  # Scan user account
  get-dependencies my-username

  # Scan with explicit token and output path
  get-dependencies my-account --token ghp_xxx --output deps.xlsx

  # Verbose logging
  get-dependencies my-account --verbose
        """,
    )

    parser.add_argument(
        "account",
        help="GitHub account name to scan (user or organization)",
    )

    parser.add_argument(
        "--token",
        help="GitHub authentication token (or set GITHUB_TOKEN env var)",
        default=os.getenv("GITHUB_TOKEN"),
    )

    parser.add_argument(
        "--output",
        "-o",
        help="Output file path (default: {org}-dependencies-{date}.xlsx)",
    )

    parser.add_argument(
        "--concurrency",
        type=int,
        default=10,
        help="Number of concurrent repository scans (default: 10)",
    )

    parser.add_argument(
        "--verbose",
        "-v",
        action="store_true",
        help="Enable verbose logging",
    )

    parser.add_argument(
        "--quiet",
        "-q",
        action="store_true",
        help="Suppress progress output, show only errors",
    )

    parser.add_argument(
        "--detailed",
        "-d",
        action="store_true",
        help="Include all columns in Excel output (version, ecosystem, usage count, repositories)",
    )

    parser.add_argument(
        "--version",
        action="version",
        version="get-dependencies 0.1.0",
    )

    args = parser.parse_args()

    # Setup logging
    setup_logging(verbose=args.verbose, quiet=args.quiet)
    logger = logging.getLogger(__name__)

    # Validate token
    if not args.token:
        logger.error("GitHub token is required. Set GITHUB_TOKEN environment variable or use --token")
        return 2

    # Validate account name
    if not args.account:
        logger.error("Account name is required")
        return 1

    # Determine output path
    if args.output:
        output_path = args.output
    else:
        date_str = datetime.now().strftime("%Y-%m-%d")
        output_path = f"{args.account}-dependencies-{date_str}.xlsx"

    logger.info(f"Starting dependency scan for account: {args.account}")
    logger.info(f"Output will be saved to: {output_path}")

    try:
        # Initialize components
        github_client = GitHubClient(token=args.token)
        rate_limiter = RateLimiter(token=args.token)
        scanner = RepositoryScanner(
            github_client=github_client,
            rate_limiter=rate_limiter,
            concurrency=args.concurrency,
        )

        # Scan account (auto-detects user vs organization)
        scan_result = scanner.scan_account(args.account)

        # Export to Excel
        exporter = ExcelExporter()
        exporter.export_to_excel(scan_result, output_path, detailed=args.detailed)

        # Print summary
        print("\n" + "=" * 60)
        print(f"Scan Complete: {args.account}")
        print("=" * 60)
        print(f"Total Repositories:       {scan_result.total_repositories}")
        print(f"Successfully Scanned:     {scan_result.scanned_repositories}")
        print(f"Failed:                   {len(scan_result.failed_repositories)}")
        print(f"Success Rate:             {scan_result.success_rate:.1f}%")
        print()
        print(f"Unique Direct Dependencies:      {scan_result.unique_direct_count}")
        print(f"Unique Transitive Dependencies:  {scan_result.unique_transitive_count}")
        print(f"Total Unique Dependencies:       {scan_result.unique_direct_count + scan_result.unique_transitive_count}")
        print()
        print(f"Report saved to: {output_path}")
        print("=" * 60)

        return 0

    except KeyboardInterrupt:
        logger.warning("\nScan interrupted by user")
        return 1

    except Exception as e:
        logger.error(f"Scan failed: {e}", exc_info=args.verbose)
        return 1


if __name__ == "__main__":
    sys.exit(main())
