"""SPDX SBOM parsing logic."""

import logging
from typing import List, Optional, Tuple

from get_dependencies.license_fetcher import LicenseFetcher
from get_dependencies.models import Dependency, License

logger = logging.getLogger(__name__)


class SBOMParser:
    """Parse SPDX SBOM JSON into Dependency objects."""

    def __init__(self, enrich_licenses: bool = True, github_token: Optional[str] = None) -> None:
        """Initialize SBOM parser.

        Args:
            enrich_licenses: Whether to fetch missing licenses from registries
            github_token: GitHub token for GitHub Actions license fetching (optional)
        """
        self.enrich_licenses = enrich_licenses
        self.license_fetcher = LicenseFetcher(github_token=github_token) if enrich_licenses else None

    def parse_sbom(self, sbom_json: dict) -> Tuple[List[Dependency], List[Dependency]]:
        """Parse SBOM JSON into direct and transitive dependencies.

        Args:
            sbom_json: SPDX SBOM JSON data

        Returns:
            Tuple of (direct_dependencies, transitive_dependencies)

        Raises:
            KeyError: If SBOM structure is invalid
            ValueError: If SBOM data cannot be parsed
        """
        # Parse all packages
        packages = sbom_json.get("packages", [])

        # Parse relationships to find root element
        relationships = sbom_json.get("relationships", [])

        # Find root element (the repository itself) from DESCRIBES relationship
        root_id = None
        for rel in relationships:
            if (rel.get("spdxElementId") == "SPDXRef-DOCUMENT"
                and rel.get("relationshipType") == "DESCRIBES"):
                root_id = rel.get("relatedSpdxElement")
                break

        if not root_id:
            logger.warning("SBOM has no DESCRIBES relationship - no dependencies found")
            return [], []

        package_map = {pkg["SPDXID"]: pkg for pkg in packages}

        # Find direct dependencies (dependencies of root)
        direct_spdx_ids = set()
        for rel in relationships:
            if (
                rel["spdxElementId"] == root_id
                and rel["relationshipType"] == "DEPENDS_ON"
                and rel["relatedSpdxElement"] != root_id
            ):
                direct_spdx_ids.add(rel["relatedSpdxElement"])

        # Find transitive dependencies (dependencies of non-root packages)
        transitive_spdx_ids = set()
        for rel in relationships:
            if (
                rel["spdxElementId"] != root_id
                and rel["relationshipType"] == "DEPENDS_ON"
                and rel["relatedSpdxElement"] not in direct_spdx_ids
                and rel["relatedSpdxElement"] != root_id
            ):
                transitive_spdx_ids.add(rel["relatedSpdxElement"])

        # Convert to Dependency objects
        direct_dependencies = []
        for spdx_id in direct_spdx_ids:
            if spdx_id in package_map:
                dep = self._convert_package_to_dependency(
                    package_map[spdx_id], relationship_type="direct"
                )
                direct_dependencies.append(dep)

        transitive_dependencies = []
        for spdx_id in transitive_spdx_ids:
            if spdx_id in package_map:
                dep = self._convert_package_to_dependency(
                    package_map[spdx_id], relationship_type="transitive"
                )
                transitive_dependencies.append(dep)

        logger.info(
            f"Parsed SBOM: {len(direct_dependencies)} direct, {len(transitive_dependencies)} transitive"
        )

        return direct_dependencies, transitive_dependencies

    def _convert_package_to_dependency(
        self, package: dict, relationship_type: str
    ) -> Dependency:
        """Convert SPDX package to Dependency object.

        Args:
            package: SPDX package dictionary
            relationship_type: "direct" or "transitive"

        Returns:
            Dependency object
        """
        name = package["name"]
        version = package.get("versionInfo", "unknown")
        spdx_id = package.get("SPDXID")

        # Extract ecosystem from PURL
        ecosystem = "unknown"
        purl = None
        external_refs = package.get("externalRefs", [])
        for ref in external_refs:
            if ref.get("referenceType") == "purl":
                purl = ref["referenceLocator"]
                # Extract ecosystem from purl (pkg:npm/name@version -> npm)
                if purl.startswith("pkg:"):
                    ecosystem = purl.split("/")[0].replace("pkg:", "")
                break

        # Parse license
        license_obj = self._parse_license(package)

        # Enrich license if unknown and enrichment is enabled
        if license_obj.is_unknown and self.enrich_licenses and self.license_fetcher:
            enriched_license = self.license_fetcher.fetch_license(ecosystem, name)
            if enriched_license:
                license_obj = enriched_license
                logger.debug(f"Enriched license for {name}: {enriched_license.spdx_identifier}")

        return Dependency(
            name=name,
            version=version,
            ecosystem=ecosystem,
            relationship_type=relationship_type,
            license=license_obj,
            purl=purl,
            spdx_id=spdx_id,
        )

    def _parse_license(self, package: dict) -> License:
        """Parse license information from package.

        Args:
            package: SPDX package dictionary

        Returns:
            License object
        """
        # Try licenseConcluded first, then licenseDeclared
        license_id = package.get("licenseConcluded") or package.get("licenseDeclared")

        if not license_id or license_id in ("NOASSERTION", "NONE"):
            return License(is_unknown=True)

        return License(spdx_identifier=license_id)
