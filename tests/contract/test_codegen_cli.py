"""Contract tests for codegen CLI interface.

These tests define the expected behavior of the 'uv run codegen' command
and MUST FAIL until the implementation is complete.
"""
import subprocess
import tempfile
import os
from pathlib import Path
import pytest


class TestCodegenCLIContract:
    """Test contract for codegen CLI command interface."""

    def test_codegen_basic_execution(self):
        """Test basic codegen command execution."""
        result = subprocess.run(
            ["uv", "run", "codegen"],
            capture_output=True,
            text=True
        )

        assert result.returncode == 0
        assert "✅ Code generation completed" in result.stdout
        assert "📁 Output directory:" in result.stdout
        assert "🔧 Generated" in result.stdout
        assert "📝 Module:" in result.stdout

    def test_codegen_custom_output_dir(self):
        """Test codegen with custom output directory."""
        with tempfile.TemporaryDirectory() as tmpdir:
            result = subprocess.run(
                ["uv", "run", "codegen", "--output-dir", tmpdir],
                capture_output=True,
                text=True
            )

            assert result.returncode == 0
            assert f"📁 Output directory: {tmpdir}" in result.stdout

    def test_codegen_custom_module_name(self):
        """Test codegen with custom module name."""
        result = subprocess.run(
            ["uv", "run", "codegen", "--module-name", "vapi_tools"],
            capture_output=True,
            text=True
        )

        assert result.returncode == 0
        assert "📝 Module: vapi_tools.py" in result.stdout

    def test_codegen_custom_scan_path(self):
        """Test codegen with custom scan path."""
        result = subprocess.run(
            ["uv", "run", "codegen", "--scan-path", "./src"],
            capture_output=True,
            text=True
        )

        assert result.returncode == 0

    def test_codegen_with_server_url(self):
        """Test codegen with server URL parameter."""
        result = subprocess.run(
            ["uv", "run", "codegen", "--server-url", "https://api.example.com"],
            capture_output=True,
            text=True
        )

        assert result.returncode == 0

    def test_codegen_creates_output_file(self):
        """Test that codegen actually creates the expected output file."""
        with tempfile.TemporaryDirectory() as tmpdir:
            result = subprocess.run(
                ["uv", "run", "codegen", "--output-dir", tmpdir, "--module-name", "test_tools"],
                capture_output=True,
                text=True
            )

            assert result.returncode == 0
            output_file = Path(tmpdir) / "test_tools.py"
            assert output_file.exists()
            assert output_file.is_file()

    def test_codegen_invalid_output_dir_permission(self):
        """Test codegen with invalid output directory permissions."""
        # Create a directory with no write permissions
        with tempfile.TemporaryDirectory() as tmpdir:
            no_write_dir = Path(tmpdir) / "no_write"
            no_write_dir.mkdir()
            no_write_dir.chmod(0o444)  # Read-only

            result = subprocess.run(
                ["uv", "run", "codegen", "--output-dir", str(no_write_dir)],
                capture_output=True,
                text=True
            )

            assert result.returncode == 1
            assert "❌ Code generation failed:" in result.stderr

    def test_codegen_invalid_scan_path(self):
        """Test codegen with non-existent scan path."""
        result = subprocess.run(
            ["uv", "run", "codegen", "--scan-path", "/nonexistent/path"],
            capture_output=True,
            text=True
        )

        assert result.returncode == 1
        assert "❌ Code generation failed:" in result.stderr

    def test_codegen_help_option(self):
        """Test codegen --help displays usage information."""
        result = subprocess.run(
            ["uv", "run", "codegen", "--help"],
            capture_output=True,
            text=True
        )

        assert result.returncode == 0
        assert "Generate Python code with CreateFunctionToolDto objects" in result.stdout
        assert "--output-dir" in result.stdout
        assert "--scan-path" in result.stdout
        assert "--server-url" in result.stdout
        assert "--module-name" in result.stdout

    def test_codegen_output_format_consistency(self):
        """Test that codegen output format matches contract specification."""
        result = subprocess.run(
            ["uv", "run", "codegen"],
            capture_output=True,
            text=True
        )

        # Parse the output to verify format
        lines = result.stdout.strip().split('\n')
        assert any("✅ Code generation completed" in line for line in lines)
        assert any("📁 Output directory:" in line for line in lines)
        assert any("🔧 Generated" in line and "tool definitions" in line for line in lines)
        assert any("📝 Module:" in line and ".py" in line for line in lines)

    def test_codegen_environment_variables(self):
        """Test codegen respects environment variables."""
        env = os.environ.copy()
        env["SERVER_URL"] = "https://env.example.com"

        result = subprocess.run(
            ["uv", "run", "codegen"],
            capture_output=True,
            text=True,
            env=env
        )

        assert result.returncode == 0

    def test_codegen_handles_no_vapi_functions(self):
        """Test codegen behavior when no @vapi_function decorators found."""
        with tempfile.TemporaryDirectory() as tmpdir:
            # Create empty Python file
            test_file = Path(tmpdir) / "empty.py"
            test_file.write_text("# No vapi functions here\n")

            result = subprocess.run(
                ["uv", "run", "codegen", "--scan-path", tmpdir],
                capture_output=True,
                text=True
            )

            assert result.returncode == 0
            assert "🔧 Generated 0 tool definitions" in result.stdout