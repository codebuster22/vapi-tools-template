"""CLI output formatting and user feedback utilities.

This module provides consistent formatting for CLI commands including
success messages, error handling, and structured output display.
"""

import sys
from typing import Dict, Any, List, Optional
from pathlib import Path
from datetime import datetime


class CLIFormatter:
    """Formatter for CLI output with emojis and consistent styling."""

    # Emoji constants for consistent output
    SUCCESS = "✅"
    ERROR = "❌"
    WARNING = "⚠️"
    INFO = "📋"
    ROCKET = "🚀"
    GLOBE = "🌍"
    TOOLS = "🔧"
    FOLDER = "📁"
    FILE = "📝"
    CHART = "📊"
    LINK = "🔗"
    CLOCK = "⏰"

    @staticmethod
    def print_success(message: str) -> None:
        """Print success message with emoji."""
        print(f"{CLIFormatter.SUCCESS} {message}")

    @staticmethod
    def print_error(message: str) -> None:
        """Print error message with emoji to stderr."""
        print(f"{CLIFormatter.ERROR} {message}", file=sys.stderr)

    @staticmethod
    def print_warning(message: str) -> None:
        """Print warning message with emoji."""
        print(f"{CLIFormatter.WARNING} {message}")

    @staticmethod
    def print_info(message: str) -> None:
        """Print info message with emoji."""
        print(f"{CLIFormatter.INFO} {message}")

    @staticmethod
    def format_codegen_success(
        output_dir: Path,
        tool_count: int,
        module_name: str
    ) -> str:
        """Format success message for codegen command.

        Args:
            output_dir: Directory where code was generated
            tool_count: Number of tools generated
            module_name: Name of generated module

        Returns:
            Formatted success message
        """
        lines = [
            f"{CLIFormatter.SUCCESS} Code generation completed",
            f"{CLIFormatter.FOLDER} Output directory: {output_dir}",
            f"{CLIFormatter.TOOLS} Generated {tool_count} tool definitions",
            f"{CLIFormatter.FILE} Module: {module_name}.py"
        ]
        return "\n".join(lines)

    @staticmethod
    def format_migrate_success(
        environment: str,
        registered_count: int,
        server_url: str,
        tool_ids: List[str]
    ) -> str:
        """Format success message for migrate command.

        Args:
            environment: Environment mode (development/staging/production)
            registered_count: Number of tools registered
            server_url: Server URL used
            tool_ids: List of registered tool IDs

        Returns:
            Formatted success message
        """
        lines = [
            f"{CLIFormatter.ROCKET} Tool migration completed",
            f"{CLIFormatter.GLOBE} Environment: {environment}",
            f"{CLIFormatter.CHART} Registered {registered_count} tools successfully",
            f"{CLIFormatter.LINK} Server URL: {server_url}",
            f"{CLIFormatter.INFO} Tool IDs: {', '.join(tool_ids[:5])}{('...' if len(tool_ids) > 5 else '')}"
        ]
        return "\n".join(lines)

    @staticmethod
    def format_migrate_partial_success(
        environment: str,
        success_count: int,
        failed_count: int,
        registration_results: List[Dict[str, Any]]
    ) -> str:
        """Format partial success message for migrate command.

        Args:
            environment: Environment mode
            success_count: Number of successful registrations
            failed_count: Number of failed registrations
            registration_results: Detailed registration results

        Returns:
            Formatted partial success message
        """
        lines = [
            f"{CLIFormatter.WARNING} Tool migration partially completed",
            f"{CLIFormatter.GLOBE} Environment: {environment}",
            f"{CLIFormatter.SUCCESS} Successful: {success_count} tools",
            f"{CLIFormatter.ERROR} Failed: {failed_count} tools",
            f"{CLIFormatter.INFO} Details:"
        ]

        # Add details for failed registrations
        for result in registration_results:
            if result.get("status") == "failed":
                error_msg = result.get("error_message", "Unknown error")[:50]
                lines.append(f"  • {result.get('function_name', 'Unknown')}: {error_msg}")

        return "\n".join(lines)

    @staticmethod
    def format_error_message(error_type: str, message: str, details: Optional[str] = None) -> str:
        """Format error message for CLI output.

        Args:
            error_type: Type of error (e.g., "Code generation", "Tool migration")
            message: Main error message
            details: Optional additional details

        Returns:
            Formatted error message
        """
        error_msg = f"{CLIFormatter.ERROR} {error_type} failed: {message}"
        if details:
            error_msg += f"\n{details}"
        return error_msg


class ProgressIndicator:
    """Simple progress indicator for CLI operations."""

    def __init__(self, total_steps: int, description: str = "Processing"):
        self.total_steps = total_steps
        self.current_step = 0
        self.description = description
        self.start_time = datetime.now()

    def step(self, message: Optional[str] = None) -> None:
        """Advance progress by one step."""
        self.current_step += 1
        percentage = (self.current_step / self.total_steps) * 100

        if message:
            print(f"{CLIFormatter.CLOCK} [{self.current_step}/{self.total_steps}] {message}")
        else:
            print(f"{CLIFormatter.CLOCK} Progress: {percentage:.1f}% ({self.current_step}/{self.total_steps})")

    def complete(self, message: Optional[str] = None) -> None:
        """Mark progress as complete."""
        duration = (datetime.now() - self.start_time).total_seconds()
        final_message = message or f"{self.description} completed in {duration:.2f}s"
        print(f"{CLIFormatter.SUCCESS} {final_message}")


class TableFormatter:
    """Simple table formatter for CLI output."""

    @staticmethod
    def format_table(headers: List[str], rows: List[List[str]], max_width: int = 80) -> str:
        """Format data as a simple table.

        Args:
            headers: Column headers
            rows: Data rows
            max_width: Maximum table width

        Returns:
            Formatted table string
        """
        if not headers or not rows:
            return "No data to display"

        # Calculate column widths
        col_widths = [len(header) for header in headers]
        for row in rows:
            for i, cell in enumerate(row[:len(headers)]):
                if i < len(col_widths):
                    col_widths[i] = max(col_widths[i], len(str(cell)))

        # Adjust for max width
        total_width = sum(col_widths) + (len(headers) - 1) * 3  # 3 chars for " | "
        if total_width > max_width:
            # Reduce column widths proportionally
            reduction = (total_width - max_width) / len(headers)
            col_widths = [max(10, int(width - reduction)) for width in col_widths]

        # Format table
        lines = []

        # Header
        header_line = " | ".join(header.ljust(col_widths[i]) for i, header in enumerate(headers))
        lines.append(header_line)

        # Separator
        separator = "-+-".join("-" * width for width in col_widths)
        lines.append(separator)

        # Rows
        for row in rows:
            formatted_cells = []
            for i, cell in enumerate(row[:len(headers)]):
                cell_str = str(cell)
                if len(cell_str) > col_widths[i]:
                    cell_str = cell_str[:col_widths[i]-3] + "..."
                formatted_cells.append(cell_str.ljust(col_widths[i]))

            lines.append(" | ".join(formatted_cells))

        return "\n".join(lines)


class JsonFormatter:
    """JSON output formatter for machine-readable output."""

    @staticmethod
    def format_codegen_result(
        success: bool,
        output_dir: str,
        tool_count: int,
        module_name: str,
        error: Optional[str] = None,
        functions: Optional[List[Dict[str, Any]]] = None
    ) -> Dict[str, Any]:
        """Format codegen result as JSON.

        Args:
            success: Whether operation succeeded
            output_dir: Output directory
            tool_count: Number of tools generated
            module_name: Generated module name
            error: Error message if failed
            functions: List of function metadata

        Returns:
            JSON-serializable result dictionary
        """
        result = {
            "success": success,
            "operation": "codegen",
            "timestamp": datetime.now().isoformat(),
            "output_directory": output_dir,
            "tool_count": tool_count,
            "module_name": module_name
        }

        if error:
            result["error"] = error

        if functions:
            result["functions"] = functions

        return result

    @staticmethod
    def format_migrate_result(
        success: bool,
        environment: str,
        server_url: str,
        registration_results: List[Dict[str, Any]],
        error: Optional[str] = None
    ) -> Dict[str, Any]:
        """Format migrate result as JSON.

        Args:
            success: Whether operation succeeded
            environment: Environment mode
            server_url: Server URL used
            registration_results: Registration results
            error: Error message if failed

        Returns:
            JSON-serializable result dictionary
        """
        successful_results = [r for r in registration_results if r.get("status") == "success"]
        failed_results = [r for r in registration_results if r.get("status") == "failed"]

        result = {
            "success": success,
            "operation": "migrate",
            "timestamp": datetime.now().isoformat(),
            "environment": environment,
            "server_url": server_url,
            "total_tools": len(registration_results),
            "successful_registrations": len(successful_results),
            "failed_registrations": len(failed_results),
            "tool_ids": [r.get("tool_id") for r in successful_results if r.get("tool_id")]
        }

        if error:
            result["error"] = error

        if registration_results:
            result["registration_details"] = registration_results

        return result


def print_codegen_success(output_dir: Path, tool_count: int, module_name: str) -> None:
    """Print formatted success message for codegen command."""
    message = CLIFormatter.format_codegen_success(output_dir, tool_count, module_name)
    print(message)


def print_migrate_success(
    environment: str,
    registered_count: int,
    server_url: str,
    tool_ids: List[str]
) -> None:
    """Print formatted success message for migrate command."""
    message = CLIFormatter.format_migrate_success(environment, registered_count, server_url, tool_ids)
    print(message)


def print_migrate_partial_success(
    environment: str,
    success_count: int,
    failed_count: int,
    registration_results: List[Dict[str, Any]]
) -> None:
    """Print formatted partial success message for migrate command."""
    message = CLIFormatter.format_migrate_partial_success(
        environment, success_count, failed_count, registration_results
    )
    print(message)


def print_error(error_type: str, message: str, details: Optional[str] = None) -> None:
    """Print formatted error message to stderr."""
    error_msg = CLIFormatter.format_error_message(error_type, message, details)
    print(error_msg, file=sys.stderr)


def print_function_summary(functions: List[Dict[str, Any]]) -> None:
    """Print summary table of discovered functions."""
    if not functions:
        print("No functions discovered")
        return

    print(f"\nDiscovered Functions ({len(functions)}):")
    headers = ["Name", "Description", "Parameters"]
    rows = []

    for func in functions:
        name = func.get("name", "Unknown")
        description = func.get("description", "")[:40] + ("..." if len(func.get("description", "")) > 40 else "")
        param_count = len(func.get("parameters", {}).get("properties", {}))
        param_str = f"{param_count} params"

        rows.append([name, description, param_str])

    table = TableFormatter.format_table(headers, rows)
    print(table)


def print_registration_summary(results: List[Dict[str, Any]]) -> None:
    """Print summary table of registration results."""
    if not results:
        print("No registration results to display")
        return

    print(f"\nRegistration Results ({len(results)}):")
    headers = ["Function", "Status", "Tool ID", "Error"]
    rows = []

    for result in results:
        name = result.get("function_name", "Unknown")
        status = result.get("status", "unknown")

        # Handle potentially None values for tool_id and error_message
        tool_id_value = result.get("tool_id") or ""
        tool_id = tool_id_value[:20] + ("..." if len(tool_id_value) > 20 else "")

        error_value = result.get("error_message") or ""
        error = error_value[:30] + ("..." if len(error_value) > 30 else "")

        # Add emoji based on status
        if status == "success":
            status = f"{CLIFormatter.SUCCESS} {status}"
        elif status == "failed":
            status = f"{CLIFormatter.ERROR} {status}"
        else:
            status = f"{CLIFormatter.WARNING} {status}"

        rows.append([name, status, tool_id, error])

    table = TableFormatter.format_table(headers, rows)
    print(table)