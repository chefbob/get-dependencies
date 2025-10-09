"""Unit tests for SBOM parser."""

import json
from pathlib import Path

import pytest

from get_dependencies.sbom_parser import SBOMParser


class TestSBOMParser:
    """Tests for SBOM parsing functionality."""

    @pytest.fixture
    def sample_sbom(self) -> dict:
        """Load sample SBOM from fixtures."""
        fixture_path = Path(__file__).parent.parent / "fixtures" / "sample_sbom.json"
        with open(fixture_path) as f:
            return json.load(f)

    def test_parse_sbom(self, sample_sbom: dict) -> None:
        """Test parsing a complete SBOM."""
        parser = SBOMParser()
        direct, transitive = parser.parse_sbom(sample_sbom)

        # Should have 2 direct dependencies (requests, react)
        assert len(direct) == 2
        direct_names = {d.name for d in direct}
        assert "requests" in direct_names
        assert "react" in direct_names

        # Should have 3 transitive dependencies (urllib3, lodash, custom-package)
        assert len(transitive) == 3
        transitive_names = {d.name for d in transitive}
        assert "urllib3" in transitive_names
        assert "lodash" in transitive_names
        assert "custom-package" in transitive_names

    def test_parse_direct_dependencies(self, sample_sbom: dict) -> None:
        """Test direct dependency detection."""
        parser = SBOMParser()
        direct, _ = parser.parse_sbom(sample_sbom)

        # All direct deps should have relationship_type="direct"
        for dep in direct:
            assert dep.relationship_type == "direct"

    def test_parse_transitive_dependencies(self, sample_sbom: dict) -> None:
        """Test transitive dependency detection."""
        parser = SBOMParser()
        _, transitive = parser.parse_sbom(sample_sbom)

        # All transitive deps should have relationship_type="transitive"
        for dep in transitive:
            assert dep.relationship_type == "transitive"

    def test_parse_ecosystem_from_purl(self, sample_sbom: dict) -> None:
        """Test ecosystem extraction from PURL."""
        parser = SBOMParser()
        direct, transitive = parser.parse_sbom(sample_sbom)

        all_deps = direct + transitive

        # Check pypi ecosystem
        requests_dep = next(d for d in all_deps if d.name == "requests")
        assert requests_dep.ecosystem == "pypi"

        # Check npm ecosystem
        react_dep = next(d for d in all_deps if d.name == "react")
        assert react_dep.ecosystem == "npm"

    def test_parse_license_information(self, sample_sbom: dict) -> None:
        """Test license parsing."""
        parser = SBOMParser()
        direct, transitive = parser.parse_sbom(sample_sbom)

        all_deps = direct + transitive

        # Check MIT license
        react_dep = next(d for d in all_deps if d.name == "react")
        assert react_dep.license is not None
        assert react_dep.license.spdx_identifier == "MIT"

        # Check Apache license
        requests_dep = next(d for d in all_deps if d.name == "requests")
        assert requests_dep.license is not None
        assert requests_dep.license.spdx_identifier == "Apache-2.0"

    def test_parse_noassertion_license(self, sample_sbom: dict) -> None:
        """Test NOASSERTION license handling."""
        parser = SBOMParser()
        direct, transitive = parser.parse_sbom(sample_sbom)

        all_deps = direct + transitive

        # Check NOASSERTION is treated as unknown
        custom_dep = next(d for d in all_deps if d.name == "custom-package")
        assert custom_dep.license is not None
        assert custom_dep.license.is_unknown is True

    def test_parse_missing_purl(self) -> None:
        """Test handling package without PURL."""
        sbom = {
            "documentDescribes": ["SPDXRef-root"],
            "packages": [
                {
                    "SPDXID": "SPDXRef-root",
                    "name": "root",
                    "versionInfo": "1.0.0",
                    "licenseConcluded": "MIT",
                },
                {
                    "SPDXID": "SPDXRef-pkg",
                    "name": "package-no-purl",
                    "versionInfo": "1.0.0",
                    "licenseConcluded": "MIT",
                    # No externalRefs
                },
            ],
            "relationships": [
                {
                    "spdxElementId": "SPDXRef-root",
                    "relatedSpdxElement": "SPDXRef-pkg",
                    "relationshipType": "DEPENDS_ON",
                }
            ],
        }

        parser = SBOMParser()
        direct, _ = parser.parse_sbom(sbom)

        # Should still parse, but with "unknown" ecosystem
        assert len(direct) == 1
        assert direct[0].ecosystem == "unknown"

    def test_parse_empty_packages(self) -> None:
        """Test handling SBOM with no packages."""
        sbom = {
            "documentDescribes": ["SPDXRef-root"],
            "packages": [],
            "relationships": [],
        }

        parser = SBOMParser()
        direct, transitive = parser.parse_sbom(sbom)

        assert len(direct) == 0
        assert len(transitive) == 0

    def test_parse_missing_license(self) -> None:
        """Test handling package with no license info."""
        sbom = {
            "documentDescribes": ["SPDXRef-root"],
            "packages": [
                {
                    "SPDXID": "SPDXRef-root",
                    "name": "root",
                    "versionInfo": "1.0.0",
                },
                {
                    "SPDXID": "SPDXRef-pkg",
                    "name": "package-no-license",
                    "versionInfo": "1.0.0",
                    "externalRefs": [
                        {
                            "referenceType": "purl",
                            "referenceLocator": "pkg:npm/package-no-license@1.0.0",
                        }
                    ],
                    # No licenseConcluded or licenseDeclared
                },
            ],
            "relationships": [
                {
                    "spdxElementId": "SPDXRef-root",
                    "relatedSpdxElement": "SPDXRef-pkg",
                    "relationshipType": "DEPENDS_ON",
                }
            ],
        }

        parser = SBOMParser()
        direct, _ = parser.parse_sbom(sbom)

        assert len(direct) == 1
        assert direct[0].license is not None
        assert direct[0].license.is_unknown is True

    def test_parse_invalid_sbom_structure(self) -> None:
        """Test handling malformed SBOM."""
        invalid_sbom = {"invalid": "structure"}

        parser = SBOMParser()

        # Should raise a helpful error
        with pytest.raises((KeyError, ValueError, TypeError)):
            parser.parse_sbom(invalid_sbom)
