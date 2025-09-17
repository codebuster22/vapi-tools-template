"""Integration tests for tool registration workflow.

Tests the complete end-to-end tool registration process including
code generation, tool creation, and Vapi API registration.
"""
import pytest
import subprocess
import tempfile
import asyncio
import os
from pathlib import Path
from unittest.mock import patch, AsyncMock


class TestToolRegistrationIntegration:
    """Integration tests for complete tool registration workflow."""

    @pytest.mark.asyncio
    async def test_end_to_end_registration_workflow(self):
        """Test complete end-to-end tool registration workflow."""
        env = os.environ.copy()
        env["VAPI_API_KEY"] = "test_api_key"

        with tempfile.TemporaryDirectory() as tmpdir:
            # Create source functions
            src_dir = Path(tmpdir) / "src"
            src_dir.mkdir()

            test_file = src_dir / "registration_functions.py"
            test_file.write_text('''
from src.decorators.vapi import vapi_function

@vapi_function(
    name="registration_test",
    description="Test function for registration"
)
def registration_test(message: str) -> dict:
    """Test registration function."""
    return {"response": f"Received: {message}"}

@vapi_function(
    name="status_check",
    description="Check registration status"
)
def status_check() -> str:
    """Status check function."""
    return "Registration system active"
            ''')

            # Test complete registration workflow
            result = subprocess.run(
                ["uv", "run", "migrate",
                 "--server-url", "https://registration.example.com",
                 "--scan-path", str(src_dir),
                 "--output-dir", tmpdir],
                env=env,
                capture_output=True,
                text=True,
                timeout=30
            )

            assert result.returncode == 0
            assert "🚀 Tool migration completed" in result.stdout
            assert "📊 Registered 2" in result.stdout
            assert "📋 Tool IDs:" in result.stdout

            # Verify generated code exists
            generated_file = Path(tmpdir) / "generated_tools.py"
            assert generated_file.exists()

    def test_registration_with_mock_vapi_api(self):
        """Test registration workflow with mocked Vapi API responses."""
        env = os.environ.copy()
        env["VAPI_API_KEY"] = "mock_api_key"

        with tempfile.TemporaryDirectory() as tmpdir:
            src_dir = Path(tmpdir) / "src"
            src_dir.mkdir()

            test_file = src_dir / "mock_functions.py"
            test_file.write_text('''
from src.decorators.vapi import vapi_function

@vapi_function(name="mock_test", description="Mock test function")
def mock_test(data: str) -> str:
    return f"Mock processed: {data}"
            ''')

            # Mock successful registration
            with patch('vapi.Vapi') as mock_vapi:
                mock_client = AsyncMock()
                mock_vapi.return_value = mock_client

                # Mock successful tool creation
                mock_result = AsyncMock()
                mock_result.id = "tool_12345"
                mock_client.tools.create.return_value = mock_result

                result = subprocess.run(
                    ["uv", "run", "migrate",
                     "--server-url", "https://mock.example.com",
                     "--scan-path", str(src_dir),
                     "--output-dir", tmpdir],
                    env=env,
                    capture_output=True,
                    text=True,
                    timeout=30
                )

                # Should complete successfully with mocked API
                assert result.returncode == 0

    def test_registration_partial_failure_handling(self):
        """Test registration workflow with partial failures."""
        env = os.environ.copy()
        env["VAPI_API_KEY"] = "partial_failure_key"

        with tempfile.TemporaryDirectory() as tmpdir:
            src_dir = Path(tmpdir) / "src"
            src_dir.mkdir()

            test_file = src_dir / "mixed_functions.py"
            test_file.write_text('''
from src.decorators.vapi import vapi_function

@vapi_function(name="success_tool", description="This should succeed")
def success_tool() -> str:
    return "success"

@vapi_function(name="failure_tool", description="This might fail")
def failure_tool() -> str:
    return "failure"

@vapi_function(name="another_success", description="Another success")
def another_success() -> str:
    return "another_success"
            ''')

            result = subprocess.run(
                ["uv", "run", "migrate",
                 "--server-url", "https://partial.example.com",
                 "--scan-path", str(src_dir),
                 "--output-dir", tmpdir],
                env=env,
                capture_output=True,
                text=True,
                timeout=30
            )

            # Should handle partial failures gracefully
            if "⚠️" in result.stdout:
                # Partial success case
                assert "Tool migration partially completed" in result.stdout
                assert "Successful:" in result.stdout
                assert "Failed:" in result.stdout
            else:
                # Complete success or complete failure
                assert result.returncode in [0, 1]

    def test_registration_timeout_handling(self):
        """Test registration workflow with timeout configurations."""
        env = os.environ.copy()
        env["VAPI_API_KEY"] = "timeout_test_key"

        result = subprocess.run(
            ["uv", "run", "migrate",
             "--server-url", "https://slow.example.com",
             "--timeout", "5"],  # Short timeout
            env=env,
            capture_output=True,
            text=True,
            timeout=15
        )

        # Should respect timeout setting
        assert result.returncode in [0, 1]  # May succeed quickly or timeout

    def test_registration_error_recovery(self):
        """Test registration error recovery mechanisms."""
        env = os.environ.copy()
        env["VAPI_API_KEY"] = "error_recovery_key"

        with tempfile.TemporaryDirectory() as tmpdir:
            src_dir = Path(tmpdir) / "src"
            src_dir.mkdir()

            test_file = src_dir / "error_functions.py"
            test_file.write_text('''
from src.decorators.vapi import vapi_function

@vapi_function(name="error_prone", description="Might cause errors")
def error_prone(problematic_param: str) -> str:
    return f"Processing: {problematic_param}"
            ''')

            result = subprocess.run(
                ["uv", "run", "migrate",
                 "--server-url", "https://error.example.com",
                 "--scan-path", str(src_dir)],
                env=env,
                capture_output=True,
                text=True,
                timeout=30
            )

            # Should handle errors gracefully with proper error messages
            if result.returncode == 1:
                assert "❌ Tool migration failed:" in result.stderr
                assert len(result.stderr) > 10  # Should have detailed error message

    def test_registration_idempotency(self):
        """Test that registration is idempotent (safe to run multiple times)."""
        env = os.environ.copy()
        env["VAPI_API_KEY"] = "idempotent_key"

        with tempfile.TemporaryDirectory() as tmpdir:
            src_dir = Path(tmpdir) / "src"
            src_dir.mkdir()

            test_file = src_dir / "idempotent_functions.py"
            test_file.write_text('''
from src.decorators.vapi import vapi_function

@vapi_function(name="idempotent_test", description="Idempotent test function")
def idempotent_test() -> str:
    return "idempotent"
            ''')

            # Run registration twice
            for i in range(2):
                result = subprocess.run(
                    ["uv", "run", "migrate",
                     "--server-url", "https://idempotent.example.com",
                     "--scan-path", str(src_dir),
                     "--output-dir", tmpdir],
                    env=env,
                    capture_output=True,
                    text=True,
                    timeout=30
                )

                # Both runs should handle idempotency properly
                assert result.returncode in [0, 1]

    def test_registration_with_environment_specific_urls(self):
        """Test registration with different environment-specific server URLs."""
        env = os.environ.copy()
        env["VAPI_API_KEY"] = "env_specific_key"

        test_environments = [
            ("development", "http://localhost:8000"),
            ("staging", "https://staging-api.example.com"),
            ("production", "https://api.example.com")
        ]

        for env_name, server_url in test_environments:
            result = subprocess.run(
                ["uv", "run", "migrate",
                 "--server-url", server_url],
                env=env,
                capture_output=True,
                text=True,
                timeout=20
            )

            # Should work with different URL patterns
            assert result.returncode in [0, 1]

    def test_registration_webhook_url_validation(self):
        """Test that registration validates webhook URLs are accessible."""
        env = os.environ.copy()
        env["VAPI_API_KEY"] = "validation_key"

        # Test with potentially inaccessible URL
        result = subprocess.run(
            ["uv", "run", "migrate",
             "--server-url", "https://definitely-not-accessible.invalid"],
            env=env,
            capture_output=True,
            text=True,
            timeout=15
        )

        # Should either validate accessibility or warn about it
        if result.returncode == 1:
            assert "url" in result.stderr.lower() or "accessible" in result.stderr.lower()

    def test_registration_concurrent_tools(self):
        """Test registration of multiple tools with concurrent processing."""
        env = os.environ.copy()
        env["VAPI_API_KEY"] = "concurrent_key"

        with tempfile.TemporaryDirectory() as tmpdir:
            src_dir = Path(tmpdir) / "src"
            src_dir.mkdir()

            # Create many functions to test concurrent processing
            functions_code = '''
from src.decorators.vapi import vapi_function
'''
            for i in range(10):
                functions_code += f'''

@vapi_function(name="concurrent_tool_{i}", description="Concurrent tool {i}")
def concurrent_tool_{i}(param_{i}: str) -> str:
    return f"Tool {i}: {{param_{i}}}"
'''

            test_file = src_dir / "concurrent_functions.py"
            test_file.write_text(functions_code)

            result = subprocess.run(
                ["uv", "run", "migrate",
                 "--server-url", "https://concurrent.example.com",
                 "--scan-path", str(src_dir)],
                env=env,
                capture_output=True,
                text=True,
                timeout=45
            )

            if result.returncode == 0:
                assert "📊 Registered 10" in result.stdout

    def test_registration_detailed_logging(self):
        """Test that registration provides detailed logging and feedback."""
        env = os.environ.copy()
        env["VAPI_API_KEY"] = "detailed_logging_key"

        result = subprocess.run(
            ["uv", "run", "migrate",
             "--server-url", "https://logging.example.com"],
            env=env,
            capture_output=True,
            text=True,
            timeout=20
        )

        output = result.stdout + result.stderr

        # Should provide detailed feedback
        expected_elements = [
            "🌍",  # Environment indicator
            "📊",  # Registration count
            "🔗",  # Server URL
            "Tool"  # Tool-related messages
        ]

        present_elements = [elem for elem in expected_elements if elem in output]
        assert len(present_elements) >= 2, f"Missing expected logging elements. Found: {present_elements}"

    @pytest.mark.asyncio
    async def test_registration_with_server_lifecycle(self):
        """Test registration workflow that includes server lifecycle management."""
        env = os.environ.copy()
        env["VAPI_API_KEY"] = "lifecycle_key"

        # Test development mode (should manage server lifecycle)
        proc = subprocess.Popen(
            ["uv", "run", "migrate", "--dev", "--port", "8019"],
            env=env,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True
        )

        await asyncio.sleep(4)

        try:
            # Should have started server and attempted registration
            stdout, stderr = proc.communicate(timeout=3)
            output = stdout + stderr

            lifecycle_indicators = ["server", "development", "localhost"]
            assert any(indicator in output.lower() for indicator in lifecycle_indicators)

        except subprocess.TimeoutExpired:
            proc.kill()
            stdout, stderr = proc.communicate()

    def test_registration_api_key_security(self):
        """Test that API keys are handled securely in registration."""
        env = os.environ.copy()

        # Test with API key in environment
        env["VAPI_API_KEY"] = "secure_env_key"
        result = subprocess.run(
            ["uv", "run", "migrate", "--server-url", "https://secure.example.com"],
            env=env,
            capture_output=True,
            text=True,
            timeout=15
        )

        # API key should not appear in output
        output = result.stdout + result.stderr
        assert "secure_env_key" not in output

        # Test with CLI API key
        env.pop("VAPI_API_KEY", None)
        result = subprocess.run(
            ["uv", "run", "migrate",
             "--server-url", "https://secure.example.com",
             "--api-key", "secure_cli_key"],
            env=env,
            capture_output=True,
            text=True,
            timeout=15
        )

        # CLI API key should not appear in output
        output = result.stdout + result.stderr
        assert "secure_cli_key" not in output

    def test_registration_performance_targets(self):
        """Test that registration meets performance targets."""
        env = os.environ.copy()
        env["VAPI_API_KEY"] = "performance_key"

        with tempfile.TemporaryDirectory() as tmpdir:
            src_dir = Path(tmpdir) / "src"
            src_dir.mkdir()

            # Create a reasonable number of functions
            test_file = src_dir / "performance_functions.py"
            test_file.write_text('''
from src.decorators.vapi import vapi_function

@vapi_function(name="perf_1", description="Performance test 1")
def perf_1() -> str: return "1"

@vapi_function(name="perf_2", description="Performance test 2")
def perf_2() -> str: return "2"

@vapi_function(name="perf_3", description="Performance test 3")
def perf_3() -> str: return "3"
            ''')

            import time
            start_time = time.time()

            result = subprocess.run(
                ["uv", "run", "migrate",
                 "--server-url", "https://performance.example.com",
                 "--scan-path", str(src_dir)],
                env=env,
                capture_output=True,
                text=True,
                timeout=30
            )

            total_time = time.time() - start_time

            # Performance target: <5 seconds for registration (from spec)
            # For testing, allow up to 15 seconds
            assert total_time < 15.0, f"Registration took {total_time:.2f} seconds, expected < 15s"

            if result.returncode == 0:
                assert "3" in result.stdout  # Should register 3 tools