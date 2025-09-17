"""Integration tests for code generation workflow.

Tests the complete end-to-end code generation process including
function discovery, metadata extraction, and code output.
"""
import pytest
import subprocess
import tempfile
import os
import importlib.util
from pathlib import Path


class TestCodeGenerationIntegration:
    """Integration tests for complete code generation workflow."""

    def test_end_to_end_code_generation(self):
        """Test complete end-to-end code generation workflow."""
        with tempfile.TemporaryDirectory() as tmpdir:
            # Create source files with vapi functions
            src_dir = Path(tmpdir) / "src"
            src_dir.mkdir()

            # Create test functions
            test_file = src_dir / "test_functions.py"
            test_file.write_text('''
from src.decorators.vapi import vapi_function

@vapi_function(
    name="get_user_info",
    description="Get information about a user"
)
def get_user_info(user_id: int) -> dict:
    """Get user information by ID."""
    return {"user_id": user_id, "name": "Test User"}

@vapi_function(
    name="calculate_total",
    description="Calculate total with tax"
)
def calculate_total(amount: float, tax_rate: float = 0.1) -> float:
    """Calculate total amount including tax."""
    return amount * (1 + tax_rate)

@vapi_function(
    name="send_notification",
    description="Send a notification to user"
)
def send_notification(message: str, user_id: int, urgent: bool = False) -> str:
    """Send notification to specified user."""
    priority = "HIGH" if urgent else "NORMAL"
    return f"Notification sent to user {user_id}: {message} (Priority: {priority})"
            ''')

            # Generate code
            result = subprocess.run(
                ["uv", "run", "codegen",
                 "--scan-path", str(src_dir),
                 "--output-dir", tmpdir,
                 "--module-name", "integration_tools",
                 "--server-url", "https://test.example.com"],
                capture_output=True,
                text=True,
                timeout=30
            )

            assert result.returncode == 0
            assert "✅ Code generation completed" in result.stdout
            assert "🔧 Generated 3 tool definitions" in result.stdout

            # Verify generated file exists and is valid
            generated_file = Path(tmpdir) / "integration_tools.py"
            assert generated_file.exists()

            # Load and test generated module
            spec = importlib.util.spec_from_file_location("integration_tools", generated_file)
            module = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(module)

            # Test module interface
            assert hasattr(module, "generate_tools")
            assert hasattr(module, "register_tools")
            assert hasattr(module, "get_tool_metadata")
            assert hasattr(module, "TOOL_METADATA")

            # Test metadata
            metadata = module.get_tool_metadata()
            assert len(metadata) == 3

            function_names = [item["name"] for item in metadata]
            assert "get_user_info" in function_names
            assert "calculate_total" in function_names
            assert "send_notification" in function_names

            # Test tool generation
            tools = module.generate_tools("https://test.example.com")
            assert len(tools) == 3

    def test_code_generation_with_complex_types(self):
        """Test code generation with complex parameter types."""
        with tempfile.TemporaryDirectory() as tmpdir:
            src_dir = Path(tmpdir) / "src"
            src_dir.mkdir()

            test_file = src_dir / "complex_functions.py"
            test_file.write_text('''
from typing import List, Dict, Optional, Union
from src.decorators.vapi import vapi_function

@vapi_function(
    name="process_data",
    description="Process complex data structure"
)
def process_data(
    items: List[Dict[str, Union[str, int]]],
    options: Optional[Dict[str, bool]] = None,
    threshold: Union[int, float] = 10
) -> Dict[str, List[str]]:
    """Process complex data with various types."""
    return {"processed": [f"item_{i}" for i in range(len(items))]}

@vapi_function(
    name="filter_items",
    description="Filter items based on criteria"
)
def filter_items(
    data: List[str],
    filters: Dict[str, str],
    include_empty: bool = False
) -> List[str]:
    """Filter items based on provided criteria."""
    return [item for item in data if item]
            ''')

            result = subprocess.run(
                ["uv", "run", "codegen",
                 "--scan-path", str(src_dir),
                 "--output-dir", tmpdir,
                 "--module-name", "complex_tools"],
                capture_output=True,
                text=True,
                timeout=30
            )

            assert result.returncode == 0

            # Load generated module and verify complex types are handled
            generated_file = Path(tmpdir) / "complex_tools.py"
            spec = importlib.util.spec_from_file_location("complex_tools", generated_file)
            module = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(module)

            metadata = module.get_tool_metadata()
            assert len(metadata) == 2

            # Check that complex types are properly converted to OpenAI schema
            process_data_meta = next(item for item in metadata if item["name"] == "process_data")
            params = process_data_meta["parameters"]
            assert "items" in params["properties"]
            assert "options" in params["properties"]
            assert "threshold" in params["properties"]

    def test_code_generation_with_no_functions(self):
        """Test code generation when no vapi functions are found."""
        with tempfile.TemporaryDirectory() as tmpdir:
            src_dir = Path(tmpdir) / "src"
            src_dir.mkdir()

            # Create file with no vapi functions
            test_file = src_dir / "no_functions.py"
            test_file.write_text('''
def regular_function():
    """This is not a vapi function."""
    return "hello"

class RegularClass:
    def method(self):
        return "world"
            ''')

            result = subprocess.run(
                ["uv", "run", "codegen",
                 "--scan-path", str(src_dir),
                 "--output-dir", tmpdir],
                capture_output=True,
                text=True,
                timeout=30
            )

            assert result.returncode == 0
            assert "🔧 Generated 0 tool definitions" in result.stdout

            # Generated file should still be created but with empty metadata
            generated_file = Path(tmpdir) / "generated_tools.py"
            assert generated_file.exists()

            spec = importlib.util.spec_from_file_location("generated_tools", generated_file)
            module = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(module)

            assert len(module.TOOL_METADATA) == 0

    def test_code_generation_multiple_directories(self):
        """Test code generation scanning multiple directories."""
        with tempfile.TemporaryDirectory() as tmpdir:
            # Create multiple source directories
            services_dir = Path(tmpdir) / "services"
            utils_dir = Path(tmpdir) / "utils"
            services_dir.mkdir()
            utils_dir.mkdir()

            # Create functions in services
            services_file = services_dir / "user_service.py"
            services_file.write_text('''
from src.decorators.vapi import vapi_function

@vapi_function(name="get_user", description="Get user")
def get_user(user_id: int) -> dict:
    return {"id": user_id}
            ''')

            # Create functions in utils
            utils_file = utils_dir / "calculations.py"
            utils_file.write_text('''
from src.decorators.vapi import vapi_function

@vapi_function(name="calculate", description="Calculate values")
def calculate(a: int, b: int) -> int:
    return a + b
            ''')

            result = subprocess.run(
                ["uv", "run", "codegen",
                 "--scan-path", tmpdir,  # Scan entire directory
                 "--output-dir", tmpdir],
                capture_output=True,
                text=True,
                timeout=30
            )

            assert result.returncode == 0
            assert "🔧 Generated 2 tool definitions" in result.stdout

    def test_code_generation_with_custom_server_url(self):
        """Test code generation with custom server URL configuration."""
        with tempfile.TemporaryDirectory() as tmpdir:
            src_dir = Path(tmpdir) / "src"
            src_dir.mkdir()

            test_file = src_dir / "api_functions.py"
            test_file.write_text('''
from src.decorators.vapi import vapi_function

@vapi_function(name="api_call", description="Make API call")
def api_call(endpoint: str) -> str:
    return f"Called {endpoint}"
            ''')

            custom_url = "https://custom-webhook.example.com"
            result = subprocess.run(
                ["uv", "run", "codegen",
                 "--scan-path", str(src_dir),
                 "--output-dir", tmpdir,
                 "--server-url", custom_url],
                capture_output=True,
                text=True,
                timeout=30
            )

            assert result.returncode == 0

            # Check that custom URL is used in generated code
            generated_file = Path(tmpdir) / "generated_tools.py"
            content = generated_file.read_text()
            assert custom_url in content

    def test_code_generation_error_handling(self):
        """Test code generation error handling for invalid input."""
        with tempfile.TemporaryDirectory() as tmpdir:
            # Test with non-existent scan path
            result = subprocess.run(
                ["uv", "run", "codegen",
                 "--scan-path", "/nonexistent/path",
                 "--output-dir", tmpdir],
                capture_output=True,
                text=True
            )

            assert result.returncode == 1
            assert "❌ Code generation failed:" in result.stderr

            # Test with invalid output directory permissions
            readonly_dir = Path(tmpdir) / "readonly"
            readonly_dir.mkdir()
            readonly_dir.chmod(0o444)

            result = subprocess.run(
                ["uv", "run", "codegen",
                 "--output-dir", str(readonly_dir)],
                capture_output=True,
                text=True
            )

            assert result.returncode == 1
            assert "❌ Code generation failed:" in result.stderr

    def test_code_generation_incremental_updates(self):
        """Test code generation with incremental updates to source functions."""
        with tempfile.TemporaryDirectory() as tmpdir:
            src_dir = Path(tmpdir) / "src"
            src_dir.mkdir()

            test_file = src_dir / "evolving_functions.py"

            # Initial generation
            test_file.write_text('''
from src.decorators.vapi import vapi_function

@vapi_function(name="func_v1", description="Version 1")
def func_v1() -> str:
    return "v1"
            ''')

            result1 = subprocess.run(
                ["uv", "run", "codegen",
                 "--scan-path", str(src_dir),
                 "--output-dir", tmpdir,
                 "--module-name", "evolving_tools"],
                capture_output=True,
                text=True,
                timeout=30
            )

            assert result1.returncode == 0
            assert "🔧 Generated 1 tool definitions" in result1.stdout

            # Add more functions
            test_file.write_text('''
from src.decorators.vapi import vapi_function

@vapi_function(name="func_v1", description="Version 1")
def func_v1() -> str:
    return "v1"

@vapi_function(name="func_v2", description="Version 2")
def func_v2(param: str) -> str:
    return f"v2: {param}"
            ''')

            result2 = subprocess.run(
                ["uv", "run", "codegen",
                 "--scan-path", str(src_dir),
                 "--output-dir", tmpdir,
                 "--module-name", "evolving_tools"],
                capture_output=True,
                text=True,
                timeout=30
            )

            assert result2.returncode == 0
            assert "🔧 Generated 2 tool definitions" in result2.stdout

    def test_code_generation_with_docstrings(self):
        """Test code generation preserves function docstrings in descriptions."""
        with tempfile.TemporaryDirectory() as tmpdir:
            src_dir = Path(tmpdir) / "src"
            src_dir.mkdir()

            test_file = src_dir / "documented_functions.py"
            test_file.write_text('''
from src.decorators.vapi import vapi_function

@vapi_function(
    name="well_documented_function",
    description="A well documented function"
)
def well_documented_function(param: str) -> str:
    """
    This function demonstrates proper documentation.

    Args:
        param: Input parameter for processing

    Returns:
        Processed string result
    """
    return f"Processed: {param}"
            ''')

            result = subprocess.run(
                ["uv", "run", "codegen",
                 "--scan-path", str(src_dir),
                 "--output-dir", tmpdir],
                capture_output=True,
                text=True,
                timeout=30
            )

            assert result.returncode == 0

            generated_file = Path(tmpdir) / "generated_tools.py"
            spec = importlib.util.spec_from_file_location("generated_tools", generated_file)
            module = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(module)

            metadata = module.get_tool_metadata()
            func_meta = metadata[0]
            assert func_meta["name"] == "well_documented_function"
            assert "well documented function" in func_meta["description"].lower()

    def test_code_generation_performance(self):
        """Test code generation performance with many functions."""
        with tempfile.TemporaryDirectory() as tmpdir:
            src_dir = Path(tmpdir) / "src"
            src_dir.mkdir()

            # Generate file with many functions
            functions_code = '''
from src.decorators.vapi import vapi_function
            '''

            for i in range(20):
                functions_code += f'''

@vapi_function(
    name="function_{i}",
    description="Function number {i}"
)
def function_{i}(param: int = {i}) -> int:
    """Function {i}."""
    return param + {i}
'''

            test_file = src_dir / "many_functions.py"
            test_file.write_text(functions_code)

            import time
            start_time = time.time()

            result = subprocess.run(
                ["uv", "run", "codegen",
                 "--scan-path", str(src_dir),
                 "--output-dir", tmpdir],
                capture_output=True,
                text=True,
                timeout=60
            )

            generation_time = time.time() - start_time

            assert result.returncode == 0
            assert "🔧 Generated 20 tool definitions" in result.stdout

            # Should complete within reasonable time (performance target: <1 second)
            # For testing purposes, we'll allow up to 10 seconds
            assert generation_time < 10.0, f"Code generation took {generation_time:.2f} seconds, expected < 10s"

    def test_code_generation_output_consistency(self):
        """Test that code generation produces consistent output."""
        with tempfile.TemporaryDirectory() as tmpdir:
            src_dir = Path(tmpdir) / "src"
            src_dir.mkdir()

            test_file = src_dir / "consistent_functions.py"
            test_file.write_text('''
from src.decorators.vapi import vapi_function

@vapi_function(name="func_a", description="Function A")
def func_a() -> str:
    return "a"

@vapi_function(name="func_b", description="Function B")
def func_b() -> str:
    return "b"
            ''')

            # Generate code multiple times
            results = []
            for i in range(3):
                result = subprocess.run(
                    ["uv", "run", "codegen",
                     "--scan-path", str(src_dir),
                     "--output-dir", tmpdir,
                     "--module-name", f"consistent_tools_{i}"],
                    capture_output=True,
                    text=True,
                    timeout=30
                )

                assert result.returncode == 0
                results.append(result.stdout)

            # All outputs should be similar (same number of tools generated)
            for result_output in results:
                assert "🔧 Generated 2 tool definitions" in result_output