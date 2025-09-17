"""Integration tests for production mode registration.

Tests the complete workflow for production mode tool registration
using external server URLs without starting local servers.
"""
import pytest
import subprocess
import os
import tempfile
from pathlib import Path
from unittest.mock import patch


class TestProductionModeRegistration:
    """Integration tests for production mode registration workflow."""

    def test_production_mode_complete_workflow(self):
        """Test complete production mode workflow with external URL."""
        env = os.environ.copy()
        env["VAPI_API_KEY"] = "test_api_key"

        result = subprocess.run(
            ["uv", "run", "migrate", "--server-url", "https://api.example.com"],
            env=env,
            capture_output=True,
            text=True,
            timeout=15
        )

        assert result.returncode == 0
        assert "🚀 Tool migration completed" in result.stdout
        assert "🌍 Environment: production" in result.stdout
        assert "https://api.example.com" in result.stdout

    def test_production_mode_no_server_startup(self):
        """Test that production mode does not start local server."""
        env = os.environ.copy()
        env["VAPI_API_KEY"] = "test_api_key"

        result = subprocess.run(
            ["uv", "run", "migrate", "--server-url", "https://production.example.com"],
            env=env,
            capture_output=True,
            text=True,
            timeout=10
        )

        # Should complete quickly without server startup
        assert result.returncode == 0
        # Should not contain server startup messages
        startup_indicators = ["starting server", "listening on", "server running"]
        output_lower = (result.stdout + result.stderr).lower()
        assert not any(indicator in output_lower for indicator in startup_indicators)

    def test_production_mode_external_url_validation(self):
        """Test production mode validates external URLs properly."""
        env = os.environ.copy()
        env["VAPI_API_KEY"] = "test_api_key"

        # Valid HTTPS URL
        result = subprocess.run(
            ["uv", "run", "migrate", "--server-url", "https://valid.example.com"],
            env=env,
            capture_output=True,
            text=True,
            timeout=10
        )
        assert result.returncode == 0

        # Invalid URL format
        result = subprocess.run(
            ["uv", "run", "migrate", "--server-url", "not-a-valid-url"],
            env=env,
            capture_output=True,
            text=True
        )
        assert result.returncode == 1
        assert "invalid" in result.stderr.lower() or "url" in result.stderr.lower()

    def test_production_mode_environment_variable_url(self):
        """Test production mode with SERVER_URL environment variable."""
        env = os.environ.copy()
        env["VAPI_API_KEY"] = "test_api_key"
        env["SERVER_URL"] = "https://env.example.com"

        # Should use environment variable when no CLI arg provided
        result = subprocess.run(
            ["uv", "run", "migrate"],
            env=env,
            capture_output=True,
            text=True,
            timeout=10
        )

        assert result.returncode == 0
        assert "https://env.example.com" in result.stdout

    def test_production_mode_cli_overrides_env(self):
        """Test that CLI arguments override environment variables."""
        env = os.environ.copy()
        env["VAPI_API_KEY"] = "test_api_key"
        env["SERVER_URL"] = "https://env.example.com"

        result = subprocess.run(
            ["uv", "run", "migrate", "--server-url", "https://cli.example.com"],
            env=env,
            capture_output=True,
            text=True,
            timeout=10
        )

        assert result.returncode == 0
        assert "https://cli.example.com" in result.stdout
        assert "https://env.example.com" not in result.stdout

    def test_production_mode_missing_server_url(self):
        """Test production mode fails gracefully without server URL."""
        env = os.environ.copy()
        env["VAPI_API_KEY"] = "test_api_key"
        env.pop("SERVER_URL", None)  # Remove env var

        result = subprocess.run(
            ["uv", "run", "migrate"],  # No CLI arg either
            env=env,
            capture_output=True,
            text=True
        )

        assert result.returncode == 1
        assert "server" in result.stderr.lower() and "url" in result.stderr.lower()

    def test_production_mode_with_existing_tools(self):
        """Test production mode registration with existing vapi functions."""
        env = os.environ.copy()
        env["VAPI_API_KEY"] = "test_api_key"

        with tempfile.TemporaryDirectory() as tmpdir:
            test_file = Path(tmpdir) / "prod_functions.py"
            test_file.write_text('''
from src.decorators.vapi import vapi_function

@vapi_function(
    name="production_function",
    description="A function for production deployment"
)
def prod_func(data: str) -> dict:
    """Production function."""
    return {"result": f"Processed: {data}"}

@vapi_function(
    name="status_check",
    description="Check system status"
)
def status_func() -> str:
    """Status check function."""
    return "OK"
            ''')

            result = subprocess.run(
                ["uv", "run", "migrate",
                 "--server-url", "https://prod.example.com",
                 "--scan-path", tmpdir],
                env=env,
                capture_output=True,
                text=True,
                timeout=15
            )

            assert result.returncode == 0
            # Should indicate found and registered tools
            assert "2" in result.stdout or "production_function" in result.stdout

    def test_production_mode_custom_timeout(self):
        """Test production mode with custom registration timeout."""
        env = os.environ.copy()
        env["VAPI_API_KEY"] = "test_api_key"

        result = subprocess.run(
            ["uv", "run", "migrate",
             "--server-url", "https://api.example.com",
             "--timeout", "60"],
            env=env,
            capture_output=True,
            text=True,
            timeout=20
        )

        assert result.returncode == 0

    def test_production_mode_custom_output_directory(self):
        """Test production mode with custom output directory."""
        env = os.environ.copy()
        env["VAPI_API_KEY"] = "test_api_key"

        with tempfile.TemporaryDirectory() as tmpdir:
            output_dir = Path(tmpdir) / "production_output"

            result = subprocess.run(
                ["uv", "run", "migrate",
                 "--server-url", "https://api.example.com",
                 "--output-dir", str(output_dir)],
                env=env,
                capture_output=True,
                text=True,
                timeout=15
            )

            assert result.returncode == 0
            assert output_dir.exists()

    def test_production_mode_api_key_validation(self):
        """Test production mode API key validation."""
        env = os.environ.copy()

        # Missing API key from environment
        env.pop("VAPI_API_KEY", None)
        result = subprocess.run(
            ["uv", "run", "migrate", "--server-url", "https://api.example.com"],
            env=env,
            capture_output=True,
            text=True
        )
        assert result.returncode == 1
        assert "VAPI_API_KEY" in result.stderr

        # API key via CLI
        result = subprocess.run(
            ["uv", "run", "migrate",
             "--server-url", "https://api.example.com",
             "--api-key", "cli_api_key"],
            env=env,
            capture_output=True,
            text=True,
            timeout=15
        )
        assert result.returncode == 0

    def test_production_mode_https_enforcement(self):
        """Test production mode enforces HTTPS for security."""
        env = os.environ.copy()
        env["VAPI_API_KEY"] = "test_api_key"

        # HTTP URL should be rejected or warned about
        result = subprocess.run(
            ["uv", "run", "migrate", "--server-url", "http://insecure.example.com"],
            env=env,
            capture_output=True,
            text=True
        )

        # Should either fail or show warning about HTTP
        output = result.stdout + result.stderr
        if result.returncode == 1:
            assert "https" in result.stderr.lower() or "secure" in result.stderr.lower()
        else:
            # If it proceeds, should warn about security
            assert "warning" in output.lower() or "http" in output.lower()

    def test_production_mode_registration_results(self):
        """Test production mode returns detailed registration results."""
        env = os.environ.copy()
        env["VAPI_API_KEY"] = "test_api_key"

        result = subprocess.run(
            ["uv", "run", "migrate", "--server-url", "https://api.example.com"],
            env=env,
            capture_output=True,
            text=True,
            timeout=15
        )

        assert result.returncode == 0

        # Should show detailed results
        expected_details = ["Tool IDs:", "Registered", "successfully"]
        for detail in expected_details:
            assert detail in result.stdout

    def test_production_mode_error_handling(self):
        """Test production mode error handling for registration failures."""
        env = os.environ.copy()
        env["VAPI_API_KEY"] = "invalid_api_key"  # Invalid key to trigger failure

        result = subprocess.run(
            ["uv", "run", "migrate", "--server-url", "https://api.example.com"],
            env=env,
            capture_output=True,
            text=True,
            timeout=15
        )

        # Should handle API errors gracefully
        if result.returncode == 1:
            assert "failed" in result.stderr.lower()
        else:
            # If partial success, should show error details
            assert "failed" in result.stdout.lower() or "error" in result.stdout.lower()

    def test_production_mode_webhook_url_generation(self):
        """Test production mode generates correct webhook URLs."""
        env = os.environ.copy()
        env["VAPI_API_KEY"] = "test_api_key"

        with tempfile.TemporaryDirectory() as tmpdir:
            # First generate code
            result = subprocess.run(
                ["uv", "run", "codegen",
                 "--output-dir", tmpdir,
                 "--server-url", "https://webhooks.example.com"],
                env=env,
                capture_output=True,
                text=True,
                timeout=10
            )

            assert result.returncode == 0

            # Check generated URLs
            generated_file = Path(tmpdir) / "generated_tools.py"
            if generated_file.exists():
                content = generated_file.read_text()
                assert "https://webhooks.example.com" in content

    def test_production_mode_concurrent_registrations(self):
        """Test production mode handles multiple tool registrations efficiently."""
        env = os.environ.copy()
        env["VAPI_API_KEY"] = "test_api_key"

        with tempfile.TemporaryDirectory() as tmpdir:
            # Create multiple tools
            test_file = Path(tmpdir) / "many_tools.py"
            test_file.write_text('''
from src.decorators.vapi import vapi_function

@vapi_function(name="tool_1", description="Tool 1")
def tool_1(): return "1"

@vapi_function(name="tool_2", description="Tool 2")
def tool_2(): return "2"

@vapi_function(name="tool_3", description="Tool 3")
def tool_3(): return "3"

@vapi_function(name="tool_4", description="Tool 4")
def tool_4(): return "4"

@vapi_function(name="tool_5", description="Tool 5")
def tool_5(): return "5"
            ''')

            result = subprocess.run(
                ["uv", "run", "migrate",
                 "--server-url", "https://api.example.com",
                 "--scan-path", tmpdir],
                env=env,
                capture_output=True,
                text=True,
                timeout=20
            )

            assert result.returncode == 0
            assert "5" in result.stdout  # Should register 5 tools

    def test_production_mode_output_format_compliance(self):
        """Test production mode output format matches specification exactly."""
        env = os.environ.copy()
        env["VAPI_API_KEY"] = "test_api_key"

        result = subprocess.run(
            ["uv", "run", "migrate", "--server-url", "https://api.example.com"],
            env=env,
            capture_output=True,
            text=True,
            timeout=15
        )

        assert result.returncode == 0

        lines = result.stdout.strip().split('\n')

        # Verify exact format from contract
        required_patterns = [
            "🚀 Tool migration completed",
            "🌍 Environment: production",
            "📊 Registered",
            "🔗 Server URL: https://api.example.com",
            "📋 Tool IDs:"
        ]

        for pattern in required_patterns:
            assert any(pattern in line for line in lines), f"Missing pattern: {pattern}"

    def test_production_mode_no_port_specification(self):
        """Test that production mode ignores port specifications."""
        env = os.environ.copy()
        env["VAPI_API_KEY"] = "test_api_key"

        result = subprocess.run(
            ["uv", "run", "migrate",
             "--server-url", "https://api.example.com",
             "--port", "8000"],  # Should be ignored
            env=env,
            capture_output=True,
            text=True,
            timeout=15
        )

        # Should succeed and ignore port (no server startup)
        assert result.returncode == 0
        assert "production" in result.stdout.lower()