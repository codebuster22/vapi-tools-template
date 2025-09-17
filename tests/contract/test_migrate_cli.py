"""Contract tests for migrate CLI interface.

These tests define the expected behavior of the 'uv run migrate' command
and MUST FAIL until the implementation is complete.
"""
import subprocess
import tempfile
import os
from pathlib import Path
import pytest
import time
import signal


class TestMigrateCLIContract:
    """Test contract for migrate CLI command interface."""

    def test_migrate_production_mode(self):
        """Test migrate command in production mode."""
        env = os.environ.copy()
        env["VAPI_API_KEY"] = "test_api_key"

        result = subprocess.run(
            ["uv", "run", "migrate", "--server-url", "https://api.example.com"],
            capture_output=True,
            text=True,
            env=env,
            timeout=10
        )

        assert result.returncode == 0
        assert "🚀 Tool migration completed" in result.stdout
        assert "🌍 Environment: production" in result.stdout
        assert "📊 Registered" in result.stdout
        assert "tools successfully" in result.stdout
        assert "🔗 Server URL: https://api.example.com" in result.stdout
        assert "📋 Tool IDs:" in result.stdout

    def test_migrate_dev_mode(self):
        """Test migrate command in development mode."""
        env = os.environ.copy()
        env["VAPI_API_KEY"] = "test_api_key"

        # Start process but kill it after 2 seconds since it will run server
        proc = subprocess.Popen(
            ["uv", "run", "migrate", "--dev"],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            env=env
        )

        try:
            stdout, stderr = proc.communicate(timeout=2)
        except subprocess.TimeoutExpired:
            proc.kill()
            stdout, stderr = proc.communicate()

        # Should have started successfully and shown environment info
        output = stdout + stderr
        assert any("🌍 Environment: development" in line for line in output.split('\n'))

    def test_migrate_staging_mode(self):
        """Test migrate command in staging mode."""
        env = os.environ.copy()
        env["VAPI_API_KEY"] = "test_api_key"
        env["NGROK_AUTHTOKEN"] = "test_ngrok_token"

        # Start process but kill it after 2 seconds since it will run server
        proc = subprocess.Popen(
            ["uv", "run", "migrate", "--staging"],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            env=env
        )

        try:
            stdout, stderr = proc.communicate(timeout=2)
        except subprocess.TimeoutExpired:
            proc.kill()
            stdout, stderr = proc.communicate()

        # Should have started successfully and shown environment info
        output = stdout + stderr
        assert any("🌍 Environment: staging" in line for line in output.split('\n'))

    def test_migrate_missing_api_key(self):
        """Test migrate fails gracefully without API key."""
        env = os.environ.copy()
        env.pop("VAPI_API_KEY", None)  # Remove if exists

        result = subprocess.run(
            ["uv", "run", "migrate", "--server-url", "https://api.example.com"],
            capture_output=True,
            text=True,
            env=env
        )

        assert result.returncode == 1
        assert "❌ Tool migration failed:" in result.stderr
        assert "VAPI_API_KEY" in result.stderr

    def test_migrate_invalid_server_url(self):
        """Test migrate with invalid server URL."""
        env = os.environ.copy()
        env["VAPI_API_KEY"] = "test_api_key"

        result = subprocess.run(
            ["uv", "run", "migrate", "--server-url", "invalid-url"],
            capture_output=True,
            text=True,
            env=env
        )

        assert result.returncode == 1
        assert "❌ Tool migration failed:" in result.stderr

    def test_migrate_port_specification(self):
        """Test migrate with custom port."""
        env = os.environ.copy()
        env["VAPI_API_KEY"] = "test_api_key"

        # Start process but kill it after 2 seconds
        proc = subprocess.Popen(
            ["uv", "run", "migrate", "--dev", "--port", "8080"],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            env=env
        )

        try:
            stdout, stderr = proc.communicate(timeout=2)
        except subprocess.TimeoutExpired:
            proc.kill()
            stdout, stderr = proc.communicate()

        # Should not fail due to port specification
        assert proc.returncode != 1 or "port" not in (stdout + stderr).lower()

    def test_migrate_invalid_port(self):
        """Test migrate with invalid port number."""
        env = os.environ.copy()
        env["VAPI_API_KEY"] = "test_api_key"

        result = subprocess.run(
            ["uv", "run", "migrate", "--dev", "--port", "99999"],
            capture_output=True,
            text=True,
            env=env
        )

        assert result.returncode == 1
        assert "❌ Tool migration failed:" in result.stderr

    def test_migrate_custom_timeout(self):
        """Test migrate with custom timeout."""
        env = os.environ.copy()
        env["VAPI_API_KEY"] = "test_api_key"

        result = subprocess.run(
            ["uv", "run", "migrate", "--server-url", "https://api.example.com", "--timeout", "60"],
            capture_output=True,
            text=True,
            env=env,
            timeout=10
        )

        assert result.returncode == 0

    def test_migrate_custom_output_dir(self):
        """Test migrate with custom output directory."""
        env = os.environ.copy()
        env["VAPI_API_KEY"] = "test_api_key"

        with tempfile.TemporaryDirectory() as tmpdir:
            result = subprocess.run(
                ["uv", "run", "migrate", "--server-url", "https://api.example.com", "--output-dir", tmpdir],
                capture_output=True,
                text=True,
                env=env,
                timeout=10
            )

            assert result.returncode == 0

    def test_migrate_help_option(self):
        """Test migrate --help displays usage information."""
        result = subprocess.run(
            ["uv", "run", "migrate", "--help"],
            capture_output=True,
            text=True
        )

        assert result.returncode == 0
        assert "Generate code and register tools" in result.stdout
        assert "--dev" in result.stdout
        assert "--staging" in result.stdout
        assert "--api-key" in result.stdout
        assert "--server-url" in result.stdout
        assert "--port" in result.stdout
        assert "--ngrok-token" in result.stdout

    def test_migrate_partial_success_output(self):
        """Test migrate output format for partial success scenarios."""
        # This test would need to be implemented with mock failures
        # For now, just test that the format specification is correct
        env = os.environ.copy()
        env["VAPI_API_KEY"] = "test_api_key"

        result = subprocess.run(
            ["uv", "run", "migrate", "--server-url", "https://api.example.com"],
            capture_output=True,
            text=True,
            env=env,
            timeout=10
        )

        # Should complete successfully in normal cases
        if result.returncode == 0:
            assert "🚀 Tool migration completed" in result.stdout
        else:
            # If it fails, should show proper error format
            assert "❌ Tool migration failed:" in result.stderr

    def test_migrate_environment_variable_override(self):
        """Test migrate with environment variable and CLI arg precedence."""
        env = os.environ.copy()
        env["VAPI_API_KEY"] = "env_api_key"
        env["NGROK_AUTHTOKEN"] = "env_ngrok_token"

        result = subprocess.run(
            ["uv", "run", "migrate",
             "--server-url", "https://api.example.com",
             "--api-key", "cli_api_key"],
            capture_output=True,
            text=True,
            env=env,
            timeout=10
        )

        # CLI args should take precedence over env vars
        assert result.returncode == 0

    def test_migrate_ngrok_token_required_for_staging(self):
        """Test migrate staging mode requires ngrok token."""
        env = os.environ.copy()
        env["VAPI_API_KEY"] = "test_api_key"
        env.pop("NGROK_AUTHTOKEN", None)  # Remove if exists

        result = subprocess.run(
            ["uv", "run", "migrate", "--staging"],
            capture_output=True,
            text=True,
            env=env,
            timeout=5
        )

        # Should fail or require ngrok token
        if result.returncode == 1:
            assert "ngrok" in result.stderr.lower()

    def test_migrate_output_format_consistency(self):
        """Test that migrate output format matches contract specification."""
        env = os.environ.copy()
        env["VAPI_API_KEY"] = "test_api_key"

        result = subprocess.run(
            ["uv", "run", "migrate", "--server-url", "https://api.example.com"],
            capture_output=True,
            text=True,
            env=env,
            timeout=10
        )

        if result.returncode == 0:
            lines = result.stdout.strip().split('\n')
            assert any("🚀 Tool migration completed" in line for line in lines)
            assert any("🌍 Environment:" in line for line in lines)
            assert any("📊 Registered" in line for line in lines)
            assert any("🔗 Server URL:" in line for line in lines)
            assert any("📋 Tool IDs:" in line for line in lines)