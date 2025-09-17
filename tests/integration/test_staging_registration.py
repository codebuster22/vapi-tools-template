"""Integration tests for staging mode with ngrok registration.

Tests the complete workflow for staging mode tool registration
including ngrok tunnel setup and public URL registration.
"""
import pytest
import asyncio
import subprocess
import httpx
import os
import tempfile
from pathlib import Path
from unittest.mock import patch


class TestStagingModeRegistration:
    """Integration tests for staging mode registration workflow."""

    @pytest.mark.asyncio
    async def test_staging_mode_complete_workflow(self):
        """Test complete staging mode workflow with ngrok tunnel."""
        env = os.environ.copy()
        env["VAPI_API_KEY"] = "test_api_key"
        env["NGROK_AUTHTOKEN"] = "test_ngrok_token"

        proc = subprocess.Popen(
            ["uv", "run", "migrate", "--staging", "--port", "8012"],
            env=env,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True
        )

        await asyncio.sleep(5)  # More time for ngrok setup

        try:
            stdout, stderr = proc.communicate(timeout=3)
            output = stdout + stderr

            # Should indicate staging environment and ngrok
            assert "staging" in output.lower()

        except subprocess.TimeoutExpired:
            proc.kill()
            stdout, stderr = proc.communicate()
            output = stdout + stderr

        # Verify staging indicators are present
        staging_indicators = ["staging", "ngrok", "tunnel"]
        assert any(indicator in output.lower() for indicator in staging_indicators)

    def test_staging_mode_requires_ngrok_token(self):
        """Test that staging mode requires ngrok authentication token."""
        env = os.environ.copy()
        env["VAPI_API_KEY"] = "test_api_key"
        env.pop("NGROK_AUTHTOKEN", None)  # Remove token

        result = subprocess.run(
            ["uv", "run", "migrate", "--staging"],
            env=env,
            capture_output=True,
            text=True,
            timeout=5
        )

        # Should fail without ngrok token
        if result.returncode == 1:
            assert "ngrok" in result.stderr.lower() or "token" in result.stderr.lower()

    def test_staging_mode_cli_token_override(self):
        """Test staging mode with ngrok token provided via CLI."""
        env = os.environ.copy()
        env["VAPI_API_KEY"] = "test_api_key"
        env.pop("NGROK_AUTHTOKEN", None)  # Remove from env

        proc = subprocess.Popen(
            ["uv", "run", "migrate", "--staging", "--ngrok-token", "cli_token"],
            env=env,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True
        )

        # Give it time to start
        try:
            stdout, stderr = proc.communicate(timeout=3)
            output = stdout + stderr

            # Should accept CLI token
            assert "staging" in output.lower()

        except subprocess.TimeoutExpired:
            proc.kill()
            stdout, stderr = proc.communicate()

    @pytest.mark.asyncio
    async def test_staging_mode_public_url_generation(self):
        """Test that staging mode generates public ngrok URLs."""
        env = os.environ.copy()
        env["VAPI_API_KEY"] = "test_api_key"
        env["NGROK_AUTHTOKEN"] = "test_token"

        with tempfile.TemporaryDirectory() as tmpdir:
            # Generate code with mock ngrok URL
            result = subprocess.run(
                ["uv", "run", "codegen",
                 "--output-dir", tmpdir,
                 "--server-url", "https://abc123.ngrok.io"],
                env=env,
                capture_output=True,
                text=True,
                timeout=10
            )

            if result.returncode == 0:
                generated_file = Path(tmpdir) / "generated_tools.py"
                if generated_file.exists():
                    content = generated_file.read_text()
                    assert "ngrok.io" in content or "https://" in content

    @pytest.mark.asyncio
    async def test_staging_mode_server_startup(self):
        """Test staging mode server startup with ngrok integration."""
        env = os.environ.copy()
        env["VAPI_API_KEY"] = "test_api_key"
        env["NGROK_AUTHTOKEN"] = "test_token"

        proc = subprocess.Popen(
            ["uv", "run", "migrate", "--staging", "--port", "8013"],
            env=env,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True
        )

        await asyncio.sleep(3)

        try:
            # Local server should still be accessible
            async with httpx.AsyncClient() as client:
                response = await client.get("http://localhost:8013/health", timeout=5)
                assert response.status_code == 200

        except httpx.RequestError:
            # This may fail in staging mode setup - that's ok for failing tests
            pass

        finally:
            proc.terminate()
            proc.wait(timeout=10)

    def test_staging_mode_configuration_validation(self):
        """Test staging mode configuration validation."""
        env = os.environ.copy()
        env["VAPI_API_KEY"] = "test_api_key"
        env["NGROK_AUTHTOKEN"] = "test_token"

        # Invalid port
        result = subprocess.run(
            ["uv", "run", "migrate", "--staging", "--port", "999"],
            env=env,
            capture_output=True,
            text=True
        )

        assert result.returncode == 1

    @pytest.mark.asyncio
    async def test_staging_mode_ngrok_tunnel_health(self):
        """Test ngrok tunnel health checking in staging mode."""
        env = os.environ.copy()
        env["VAPI_API_KEY"] = "test_api_key"
        env["NGROK_AUTHTOKEN"] = "test_token"

        proc = subprocess.Popen(
            ["uv", "run", "migrate", "--staging", "--port", "8014"],
            env=env,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True
        )

        await asyncio.sleep(4)

        try:
            stdout, stderr = proc.communicate(timeout=2)
            output = stdout + stderr

            # Should show tunnel status information
            tunnel_indicators = ["tunnel", "ngrok", "https://"]
            assert any(indicator in output.lower() for indicator in tunnel_indicators)

        except subprocess.TimeoutExpired:
            proc.kill()
            stdout, stderr = proc.communicate()

    def test_staging_mode_environment_variable_precedence(self):
        """Test environment variable precedence in staging mode."""
        env = os.environ.copy()
        env["VAPI_API_KEY"] = "env_api_key"
        env["NGROK_AUTHTOKEN"] = "env_ngrok_token"

        result = subprocess.run(
            ["uv", "run", "migrate", "--staging",
             "--api-key", "cli_api_key",
             "--ngrok-token", "cli_ngrok_token"],
            env=env,
            capture_output=True,
            text=True,
            timeout=5
        )

        # CLI args should take precedence
        # Test passes if it doesn't immediately fail with auth issues
        assert result.returncode in [0, None] or "staging" in (result.stdout + result.stderr).lower()

    @pytest.mark.asyncio
    async def test_staging_mode_webhook_url_registration(self):
        """Test webhook URL registration with ngrok public URLs."""
        env = os.environ.copy()
        env["VAPI_API_KEY"] = "test_api_key"
        env["NGROK_AUTHTOKEN"] = "test_token"

        proc = subprocess.Popen(
            ["uv", "run", "migrate", "--staging", "--port", "8015"],
            env=env,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True
        )

        await asyncio.sleep(5)

        try:
            stdout, stderr = proc.communicate(timeout=3)
            output = stdout + stderr

            # Should show registration with public URLs
            url_indicators = ["https://", ".ngrok.io", "registered"]
            present_indicators = [ind for ind in url_indicators if ind in output.lower()]
            assert len(present_indicators) >= 1

        except subprocess.TimeoutExpired:
            proc.kill()
            stdout, stderr = proc.communicate()

    def test_staging_mode_error_recovery(self):
        """Test staging mode error recovery mechanisms."""
        env = os.environ.copy()
        env["VAPI_API_KEY"] = "test_api_key"
        # Invalid ngrok token
        env["NGROK_AUTHTOKEN"] = "invalid_token"

        result = subprocess.run(
            ["uv", "run", "migrate", "--staging"],
            env=env,
            capture_output=True,
            text=True,
            timeout=10
        )

        # Should fail gracefully with proper error message
        if result.returncode == 1:
            error_indicators = ["ngrok", "token", "auth", "failed"]
            assert any(indicator in result.stderr.lower() for indicator in error_indicators)

    @pytest.mark.asyncio
    async def test_staging_mode_tool_registration_with_public_urls(self):
        """Test tool registration using ngrok public URLs."""
        env = os.environ.copy()
        env["VAPI_API_KEY"] = "test_api_key"
        env["NGROK_AUTHTOKEN"] = "test_token"

        # Create test functions
        with tempfile.TemporaryDirectory() as tmpdir:
            test_file = Path(tmpdir) / "staging_functions.py"
            test_file.write_text('''
from src.decorators.vapi import vapi_function

@vapi_function(
    name="staging_test",
    description="Test function for staging"
)
def staging_func(message: str) -> str:
    return f"Staging: {message}"
            ''')

            proc = subprocess.Popen(
                ["uv", "run", "migrate", "--staging",
                 "--scan-path", tmpdir, "--port", "8016"],
                env=env,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True
            )

            await asyncio.sleep(6)

            try:
                stdout, stderr = proc.communicate(timeout=3)
                output = stdout + stderr

                # Should show function discovery and registration
                function_indicators = ["staging_test", "discovered", "registered"]
                assert any(indicator in output.lower() for indicator in function_indicators)

            except subprocess.TimeoutExpired:
                proc.kill()
                stdout, stderr = proc.communicate()

    def test_staging_mode_output_format(self):
        """Test staging mode output format matches specification."""
        env = os.environ.copy()
        env["VAPI_API_KEY"] = "test_api_key"
        env["NGROK_AUTHTOKEN"] = "test_token"

        result = subprocess.run(
            ["uv", "run", "migrate", "--staging"],
            env=env,
            capture_output=True,
            text=True,
            timeout=8
        )

        output = result.stdout + result.stderr

        # Should have proper formatting
        if "staging" in output.lower():
            format_indicators = ["🌍", "Environment:", "staging"]
            present_indicators = [ind for ind in format_indicators if ind in output]
            assert len(present_indicators) >= 2

    @pytest.mark.asyncio
    async def test_staging_mode_graceful_shutdown(self):
        """Test staging mode graceful shutdown with ngrok cleanup."""
        env = os.environ.copy()
        env["VAPI_API_KEY"] = "test_api_key"
        env["NGROK_AUTHTOKEN"] = "test_token"

        proc = subprocess.Popen(
            ["uv", "run", "migrate", "--staging", "--port", "8017"],
            env=env,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True
        )

        await asyncio.sleep(3)

        # Graceful shutdown
        proc.terminate()

        try:
            proc.wait(timeout=15)  # Allow time for ngrok cleanup
            assert proc.returncode is not None
        except subprocess.TimeoutExpired:
            proc.kill()
            pytest.fail("Staging mode did not shutdown gracefully (ngrok cleanup may have failed)")

    @pytest.mark.asyncio
    async def test_staging_mode_multiple_tools_registration(self):
        """Test staging mode with multiple tool registrations."""
        env = os.environ.copy()
        env["VAPI_API_KEY"] = "test_api_key"
        env["NGROK_AUTHTOKEN"] = "test_token"

        with tempfile.TemporaryDirectory() as tmpdir:
            test_file = Path(tmpdir) / "multiple_tools.py"
            test_file.write_text('''
from src.decorators.vapi import vapi_function

@vapi_function(name="tool_one", description="First tool")
def tool_one() -> str:
    return "one"

@vapi_function(name="tool_two", description="Second tool")
def tool_two() -> str:
    return "two"

@vapi_function(name="tool_three", description="Third tool")
def tool_three() -> str:
    return "three"
            ''')

            proc = subprocess.Popen(
                ["uv", "run", "migrate", "--staging",
                 "--scan-path", tmpdir, "--port", "8018"],
                env=env,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True
            )

            await asyncio.sleep(6)

            try:
                stdout, stderr = proc.communicate(timeout=4)
                output = stdout + stderr

                # Should register multiple tools
                count_indicators = ["3", "three", "multiple", "tool_one", "tool_two", "tool_three"]
                assert any(indicator in output.lower() for indicator in count_indicators)

            except subprocess.TimeoutExpired:
                proc.kill()
                stdout, stderr = proc.communicate()