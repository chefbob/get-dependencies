"""Excel file generation for dependency reports."""

import logging
from pathlib import Path

from openpyxl import Workbook
from openpyxl.styles import Font
from openpyxl.utils import get_column_letter

from get_dependencies.models import ScanResult

logger = logging.getLogger(__name__)


class ExcelExporter:
    """Export scan results to Excel format."""

    def export_to_excel(self, scan_result: ScanResult, output_path: str, detailed: bool = False) -> None:
        """Generate Excel file with dependency data.

        Args:
            scan_result: Scan results to export
            output_path: Path to output Excel file
            detailed: If True, include all columns; if False, only show name and license
        """
        logger.info(f"Exporting results to Excel: {output_path}")

        wb = Workbook()

        # Remove default sheet
        if "Sheet" in wb.sheetnames:
            wb.remove(wb["Sheet"])

        # Create sheets
        self._create_direct_dependencies_sheet(wb, scan_result, detailed)
        self._create_transitive_dependencies_sheet(wb, scan_result, detailed)
        self._create_summary_sheet(wb, scan_result)
        self._create_errors_sheet(wb, scan_result)

        # Save workbook
        wb.save(output_path)
        logger.info(f"Excel export complete: {output_path}")

    def _create_direct_dependencies_sheet(self, wb: Workbook, scan_result: ScanResult, detailed: bool = False) -> None:
        """Create Direct Dependencies sheet."""
        ws = wb.create_sheet("Direct Dependencies")

        # Headers - simple or detailed
        if detailed:
            headers = ["Package Name", "Version", "Ecosystem", "License", "Used By (Count)", "Repositories"]
        else:
            headers = ["Package Name", "License"]

        ws.append(headers)

        # Format headers
        for col_num, _ in enumerate(headers, 1):
            cell = ws.cell(row=1, column=col_num)
            cell.font = Font(bold=True)

        # Add data rows
        for dep_usage in sorted(
            scan_result.direct_dependencies.values(),
            key=lambda x: x.dependency.name.lower()
        ):
            dep = dep_usage.dependency
            license_name = dep.license.display_name if dep.license else "Unknown"

            if detailed:
                repos_list = ", ".join(sorted(dep_usage.repositories))
                ws.append([
                    dep.name,
                    dep.version,
                    dep.ecosystem,
                    license_name,
                    dep_usage.usage_count,
                    repos_list,
                ])
            else:
                ws.append([
                    dep.name,
                    license_name,
                ])

        # Auto-size columns - only the columns we created
        self._auto_size_columns(ws, len(headers))

        # Enable auto-filter
        ws.auto_filter.ref = ws.dimensions

        # Freeze header row
        ws.freeze_panes = "A2"

    def _create_transitive_dependencies_sheet(
        self, wb: Workbook, scan_result: ScanResult, detailed: bool = False
    ) -> None:
        """Create Transitive Dependencies sheet."""
        ws = wb.create_sheet("Transitive Dependencies")

        # Headers - simple or detailed
        if detailed:
            headers = ["Package Name", "Version", "Ecosystem", "License", "Used By (Count)", "Repositories"]
        else:
            headers = ["Package Name", "License"]

        ws.append(headers)

        # Format headers
        for col_num, _ in enumerate(headers, 1):
            cell = ws.cell(row=1, column=col_num)
            cell.font = Font(bold=True)

        # Add data rows
        for dep_usage in sorted(
            scan_result.transitive_dependencies.values(),
            key=lambda x: x.dependency.name.lower()
        ):
            dep = dep_usage.dependency
            license_name = dep.license.display_name if dep.license else "Unknown"

            if detailed:
                repos_list = ", ".join(sorted(dep_usage.repositories))
                ws.append([
                    dep.name,
                    dep.version,
                    dep.ecosystem,
                    license_name,
                    dep_usage.usage_count,
                    repos_list,
                ])
            else:
                ws.append([
                    dep.name,
                    license_name,
                ])

        # Auto-size columns - only the columns we created
        self._auto_size_columns(ws, len(headers))

        # Enable auto-filter
        ws.auto_filter.ref = ws.dimensions

        # Freeze header row
        ws.freeze_panes = "A2"

    def _create_summary_sheet(self, wb: Workbook, scan_result: ScanResult) -> None:
        """Create Summary sheet with scan statistics."""
        ws = wb.create_sheet("Summary", 0)  # Insert as first sheet

        # Summary data
        summary_data = [
            ["Scan Summary", ""],
            ["", ""],
            ["Organization", scan_result.organization],
            ["Scan Date", scan_result.scan_timestamp.strftime("%Y-%m-%d %H:%M:%S")],
            ["", ""],
            ["Repository Statistics", ""],
            ["Total Repositories", scan_result.total_repositories],
            ["Successfully Scanned", scan_result.scanned_repositories],
            ["Failed", len(scan_result.failed_repositories)],
            ["Success Rate", f"{scan_result.success_rate:.1f}%"],
            ["", ""],
            ["Dependency Statistics", ""],
            ["Unique Direct Dependencies", scan_result.unique_direct_count],
            ["Unique Transitive Dependencies", scan_result.unique_transitive_count],
            ["Total Unique Dependencies", scan_result.unique_direct_count + scan_result.unique_transitive_count],
        ]

        for row in summary_data:
            ws.append(row)

        # Format headers
        for row_num in [1, 6, 12]:
            cell = ws.cell(row=row_num, column=1)
            cell.font = Font(bold=True, size=12)

        # Auto-size columns - summary has 2 columns
        self._auto_size_columns(ws, 2)

    def _create_errors_sheet(self, wb: Workbook, scan_result: ScanResult) -> None:
        """Create Errors sheet with failed repositories."""
        if not scan_result.failed_repositories:
            return

        ws = wb.create_sheet("Errors")

        # Headers
        headers = ["Repository", "Error Type", "Error Message", "Timestamp"]
        ws.append(headers)

        # Format headers
        for col_num, _ in enumerate(headers, 1):
            cell = ws.cell(row=1, column=col_num)
            cell.font = Font(bold=True)

        # Add data rows
        for error in scan_result.failed_repositories:
            ws.append([
                error.repository_full_name,
                error.error_type,
                error.error_message,
                error.timestamp.strftime("%Y-%m-%d %H:%M:%S"),
            ])

        # Auto-size columns - only the columns we created
        self._auto_size_columns(ws, len(headers))

        # Enable auto-filter
        ws.auto_filter.ref = ws.dimensions

        # Freeze header row
        ws.freeze_panes = "A2"

    def _auto_size_columns(self, ws, num_columns: int) -> None:
        """Auto-size specified number of columns in worksheet.

        Args:
            ws: Worksheet to auto-size
            num_columns: Number of columns to process (only columns that exist)
        """
        # First, clear all column dimensions to prevent unused columns from showing
        # This ensures we only have columns that we explicitly set
        for col_letter in list(ws.column_dimensions.keys()):
            del ws.column_dimensions[col_letter]

        # Now set widths only for the columns we actually use
        for col_num in range(1, num_columns + 1):
            max_length = 0
            column_letter = get_column_letter(col_num)

            # Check all rows in this column
            for row_num in range(1, ws.max_row + 1):
                cell = ws.cell(row=row_num, column=col_num)
                if cell.value:
                    cell_length = len(str(cell.value))
                    max_length = max(max_length, cell_length)

            # Set column width (add some padding)
            adjusted_width = min(max_length + 2, 50)
            ws.column_dimensions[column_letter].width = adjusted_width
