"""Fetch license information from package registries."""

import logging
import time
from typing import Optional

import requests

from get_dependencies.models import License

logger = logging.getLogger(__name__)


class LicenseFetcher:
    """Fetch license information from various package registries."""

    def __init__(self, timeout: int = 10, github_token: Optional[str] = None, rate_limiter=None) -> None:
        """Initialize license fetcher.

        Args:
            timeout: Request timeout in seconds
            github_token: GitHub token for API authentication (optional)
            rate_limiter: Optional RateLimiter instance for GitHub API calls
        """
        self.timeout = timeout
        self.github_token = github_token
        self.rate_limiter = rate_limiter
        self.session = requests.Session()
        self.session.headers.update({"User-Agent": "get-dependencies"})
        if github_token:
            self.session.headers.update({"Authorization": f"token {github_token}"})

    def _make_github_request(self, url: str, timeout: Optional[int] = None, max_retries: int = 3) -> requests.Response:
        """Make a GitHub API request with rate limiting and retries.

        Args:
            url: Request URL
            timeout: Request timeout in seconds (uses self.timeout if None)
            max_retries: Maximum number of retries for 500 errors (default: 3)

        Returns:
            Response object

        Raises:
            requests.exceptions.HTTPError: If request fails after all retries
        """
        if timeout is None:
            timeout = self.timeout

        last_error = None

        for attempt in range(max_retries):
            try:
                # Check rate limit before request if rate_limiter is available
                if self.rate_limiter and "api.github.com" in url:
                    try:
                        rate_limit = self.rate_limiter.check_rate_limit()
                        if self.rate_limiter.should_wait(rate_limit):
                            logger.warning(f"Rate limit low ({rate_limit.remaining}/{rate_limit.limit}), waiting...")
                            self.rate_limiter.wait_for_rate_limit(rate_limit)
                    except Exception as e:
                        logger.debug(f"Rate limit check failed: {e}")

                response = self.session.get(url, timeout=timeout)

                # Check for 500 errors and retry
                if response.status_code >= 500 and response.status_code < 600:
                    if attempt < max_retries - 1:
                        wait_time = 10  # Wait 10 seconds
                        logger.warning(
                            f"Server error {response.status_code} for {url}, "
                            f"retrying in {wait_time}s (attempt {attempt + 1}/{max_retries})"
                        )
                        time.sleep(wait_time)
                        continue
                    else:
                        # Last attempt, let it raise
                        response.raise_for_status()

                # Check rate limit from response headers for GitHub API
                if self.rate_limiter and "api.github.com" in url and response.status_code != 404:
                    rate_status = self.rate_limiter.parse_rate_limit_from_headers(dict(response.headers))
                    if rate_status and self.rate_limiter.should_wait(rate_status):
                        logger.warning(
                            f"Rate limit low after request ({rate_status.remaining}/{rate_status.limit}), waiting..."
                        )
                        self.rate_limiter.wait_for_rate_limit(rate_status)

                return response

            except requests.exceptions.HTTPError as e:
                last_error = e
                # If it's a 5xx error and we have retries left, continue
                if e.response and e.response.status_code >= 500 and e.response.status_code < 600 and attempt < max_retries - 1:
                    wait_time = 10
                    logger.warning(
                        f"Server error {e.response.status_code} for {url}, "
                        f"retrying in {wait_time}s (attempt {attempt + 1}/{max_retries})"
                    )
                    time.sleep(wait_time)
                    continue
                else:
                    raise

            except requests.exceptions.RequestException as e:
                last_error = e
                # For network errors, retry with exponential backoff
                if attempt < max_retries - 1:
                    wait_time = min(2 ** attempt, 10)  # Cap at 10 seconds
                    logger.warning(
                        f"Request error for {url}: {e}, "
                        f"retrying in {wait_time}s (attempt {attempt + 1}/{max_retries})"
                    )
                    time.sleep(wait_time)
                    continue
                else:
                    raise

        # Should not reach here, but just in case
        if last_error:
            raise last_error
        raise RuntimeError(f"Failed to complete request to {url} after {max_retries} attempts")

    def fetch_license(self, ecosystem: str, package_name: str) -> Optional[License]:
        """Fetch license for a package from its registry.

        Args:
            ecosystem: Package ecosystem (npm, pypi, maven, etc.)
            package_name: Package name

        Returns:
            License object or None if not found
        """
        try:
            if ecosystem == "npm":
                return self._fetch_npm_license(package_name)
            elif ecosystem == "pypi":
                return self._fetch_pypi_license(package_name)
            elif ecosystem == "maven":
                return self._fetch_maven_license(package_name)
            elif ecosystem == "nuget":
                return self._fetch_nuget_license(package_name)
            elif ecosystem == "gem":
                return self._fetch_rubygems_license(package_name)
            elif ecosystem == "cargo":
                return self._fetch_crates_license(package_name)
            elif ecosystem == "go":
                return self._fetch_go_license(package_name)
            elif ecosystem == "githubactions":
                return self._fetch_github_actions_license(package_name)
            else:
                logger.debug(f"No license fetcher for ecosystem: {ecosystem}")
                return None
        except Exception as e:
            logger.debug(f"Failed to fetch license for {ecosystem}/{package_name}: {e}")
            return None

    def _fetch_npm_license(self, package_name: str) -> Optional[License]:
        """Fetch license from npm registry."""
        url = f"https://registry.npmjs.org/{package_name}"
        response = self.session.get(url, timeout=self.timeout)
        response.raise_for_status()

        data = response.json()
        latest_version = data.get("dist-tags", {}).get("latest")
        if latest_version and "versions" in data:
            version_data = data["versions"].get(latest_version, {})
            license_info = version_data.get("license")

            if isinstance(license_info, str):
                return License(spdx_identifier=license_info)
            elif isinstance(license_info, dict):
                return License(spdx_identifier=license_info.get("type", "UNKNOWN"))

        return None

    def _fetch_pypi_license(self, package_name: str) -> Optional[License]:
        """Fetch license from PyPI."""
        url = f"https://pypi.org/pypi/{package_name}/json"
        response = self.session.get(url, timeout=self.timeout)
        response.raise_for_status()

        data = response.json()
        info = data.get("info", {})

        # Try classifiers first (more standardized)
        classifiers = info.get("classifiers", [])
        for classifier in classifiers:
            if classifier.startswith("License :: OSI Approved :: "):
                license_name = classifier.replace("License :: OSI Approved :: ", "")
                return License(spdx_identifier=self._normalize_license_name(license_name))

        # Fall back to license field, but only if it looks like a short identifier
        license_str = info.get("license")
        if license_str and license_str.strip() and license_str not in ("UNKNOWN", ""):
            # Skip if it looks like full license text (contains newlines or is very long)
            if "\n" not in license_str and len(license_str) < 100:
                # Try to normalize common license names to SPDX identifiers
                normalized = self._normalize_license_name(license_str.strip())
                return License(spdx_identifier=normalized)

        # Last resort: try to get license from GitHub repository if available
        if self.github_token:
            github_repo = self._extract_github_repo_from_pypi(info)
            if github_repo:
                return self._fetch_github_actions_license(github_repo)

        return None

    def _fetch_maven_license(self, package_name: str) -> Optional[License]:
        """Fetch license from Maven Central."""
        # Maven packages are in format "group:artifact"
        if ":" not in package_name:
            return None

        group_id, artifact_id = package_name.split(":", 1)
        group_path = group_id.replace(".", "/")

        # Try to get metadata
        url = f"https://repo1.maven.org/maven2/{group_path}/{artifact_id}/maven-metadata.xml"
        try:
            response = self.session.get(url, timeout=self.timeout)
            response.raise_for_status()
            # For now, return None as parsing Maven POM requires XML parsing
            # This is a placeholder for future enhancement
            return None
        except Exception:
            return None

    def _fetch_nuget_license(self, package_name: str) -> Optional[License]:
        """Fetch license from NuGet."""
        url = f"https://api.nuget.org/v3-flatcontainer/{package_name.lower()}/index.json"
        response = self.session.get(url, timeout=self.timeout)
        response.raise_for_status()

        data = response.json()
        versions = data.get("versions", [])
        if versions:
            # Get latest version's nuspec
            latest = versions[-1]
            nuspec_url = f"https://api.nuget.org/v3-flatcontainer/{package_name.lower()}/{latest}/{package_name.lower()}.nuspec"
            # Placeholder - would need XML parsing
            return None

        return None

    def _fetch_rubygems_license(self, package_name: str) -> Optional[License]:
        """Fetch license from RubyGems."""
        url = f"https://rubygems.org/api/v1/gems/{package_name}.json"
        response = self.session.get(url, timeout=self.timeout)
        response.raise_for_status()

        data = response.json()
        licenses = data.get("licenses")
        if licenses and isinstance(licenses, list) and len(licenses) > 0:
            return License(spdx_identifier=licenses[0])

        return None

    def _fetch_crates_license(self, package_name: str) -> Optional[License]:
        """Fetch license from crates.io."""
        url = f"https://crates.io/api/v1/crates/{package_name}"
        response = self.session.get(url, timeout=self.timeout)
        response.raise_for_status()

        data = response.json()
        crate = data.get("crate", {})
        license_str = crate.get("license")
        if license_str:
            return License(spdx_identifier=license_str)

        return None

    def _fetch_go_license(self, package_name: str) -> Optional[License]:
        """Fetch license from Go packages (pkg.go.dev)."""
        # Go module license detection is complex and requires accessing
        # the actual repository. For now, return None.
        # Future enhancement: use pkg.go.dev API
        return None

    def _fetch_github_actions_license(self, package_name: str) -> Optional[License]:
        """Fetch license from GitHub Actions (GitHub repository).

        Args:
            package_name: GitHub action name in format "owner/repo"

        Returns:
            License object or None if not found
        """
        # GitHub Actions are repositories, so package_name is "owner/repo"
        url = f"https://api.github.com/repos/{package_name}"
        response = self._make_github_request(url)
        response.raise_for_status()

        data = response.json()
        license_info = data.get("license")

        if license_info and isinstance(license_info, dict):
            spdx_id = license_info.get("spdx_id")
            if spdx_id and spdx_id != "NOASSERTION":
                return License(spdx_identifier=spdx_id)

        # If GitHub doesn't auto-detect license, try to parse LICENSE file
        # (common for dual-licensed packages like Apache/BSD)
        try:
            license_from_file = self._parse_license_file(package_name)
            if license_from_file:
                return license_from_file
        except Exception:
            pass

        return None

    def _parse_license_file(self, repo: str) -> Optional[License]:
        """Parse LICENSE file from GitHub repository.

        Args:
            repo: Repository in "owner/repo" format

        Returns:
            License object or None if not found
        """
        # Try common license file names
        for filename in ["LICENSE", "LICENSE.txt", "LICENSE.md", "LICENSE.APACHE", "LICENSE.BSD"]:
            try:
                url = f"https://raw.githubusercontent.com/{repo}/main/{filename}"
                response = self.session.get(url, timeout=self.timeout)

                # Try master branch if main doesn't exist
                if response.status_code == 404:
                    url = f"https://raw.githubusercontent.com/{repo}/master/{filename}"
                    response = self.session.get(url, timeout=self.timeout)

                if response.status_code == 200:
                    content = response.text.lower()

                    # Check for common license patterns
                    if "apache license" in content and "version 2.0" in content:
                        return License(spdx_identifier="Apache-2.0")
                    elif "bsd" in content and "3-clause" in content:
                        return License(spdx_identifier="BSD-3-Clause")
                    elif "bsd" in content and "2-clause" in content:
                        return License(spdx_identifier="BSD-2-Clause")
                    elif "mit license" in content:
                        return License(spdx_identifier="MIT")
                    elif "gnu general public license" in content and "version 3" in content:
                        return License(spdx_identifier="GPL-3.0")
                    elif "gnu lesser general public license" in content:
                        return License(spdx_identifier="LGPL-3.0")

            except Exception:
                continue

        return None

    def _extract_github_repo_from_pypi(self, pypi_info: dict) -> Optional[str]:
        """Extract GitHub repository owner/name from PyPI package info.

        Args:
            pypi_info: PyPI package info dictionary

        Returns:
            GitHub repository in "owner/repo" format, or None
        """
        # Check project_urls for common GitHub keys
        project_urls = pypi_info.get("project_urls", {})

        # Try common keys
        for key in ["Source", "source", "Homepage", "homepage", "Repository", "repository"]:
            url = project_urls.get(key, "")
            if "github.com" in url:
                # Extract owner/repo from URL
                parts = url.rstrip("/").split("github.com/")
                if len(parts) > 1:
                    repo_path = parts[1].split("/")
                    if len(repo_path) >= 2:
                        return f"{repo_path[0]}/{repo_path[1]}"

        # Also check home_page field
        home_page = pypi_info.get("home_page", "")
        if "github.com" in home_page:
            parts = home_page.rstrip("/").split("github.com/")
            if len(parts) > 1:
                repo_path = parts[1].split("/")
                if len(repo_path) >= 2:
                    return f"{repo_path[0]}/{repo_path[1]}"

        return None

    def _normalize_license_name(self, license_name: str) -> str:
        """Normalize license name to SPDX identifier.

        Args:
            license_name: License name from classifier or license field

        Returns:
            SPDX identifier
        """
        mappings = {
            # PyPI classifiers
            "MIT License": "MIT",
            "Apache Software License": "Apache-2.0",
            "BSD License": "BSD-3-Clause",
            "GNU General Public License v3 (GPLv3)": "GPL-3.0",
            "GNU General Public License v2 (GPLv2)": "GPL-2.0",
            "Mozilla Public License 2.0 (MPL 2.0)": "MPL-2.0",
            "ISC License (ISCL)": "ISC",
            # Common license field variations
            "BSD 3-Clause License": "BSD-3-Clause",
            "BSD-3-Clause License": "BSD-3-Clause",
            "Apache License 2.0": "Apache-2.0",
            "Apache-2.0 License": "Apache-2.0",
            "MIT": "MIT",
        }

        return mappings.get(license_name, license_name)
