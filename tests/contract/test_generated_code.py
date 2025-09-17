"""Contract tests for generated code module structure.

These tests define the expected structure and interface of code generated
by the codegen command and MUST FAIL until the implementation is complete.
"""
import subprocess
import tempfile
import importlib.util
import sys
from pathlib import Path
import pytest
import ast
import inspect
from typing import List, Dict, Any


class TestGeneratedCodeContract:
    """Test contract for generated code module structure and interface."""

    def test_generated_module_structure(self):
        """Test that generated module has the correct structure."""
        with tempfile.TemporaryDirectory() as tmpdir:
            # Generate code first
            result = subprocess.run(
                ["uv", "run", "codegen", "--output-dir", tmpdir, "--module-name", "test_tools"],
                capture_output=True,
                text=True
            )

            assert result.returncode == 0

            # Load the generated module
            module_path = Path(tmpdir) / "test_tools.py"
            assert module_path.exists()

            spec = importlib.util.spec_from_file_location("test_tools", module_path)
            module = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(module)

            # Test required functions exist
            assert hasattr(module, "generate_tools")
            assert hasattr(module, "register_tools")
            assert hasattr(module, "get_tool_metadata")

            # Test required constants exist
            assert hasattr(module, "TOOL_METADATA")

    def test_generate_tools_function_contract(self):
        """Test generate_tools function signature and behavior."""
        with tempfile.TemporaryDirectory() as tmpdir:
            result = subprocess.run(
                ["uv", "run", "codegen", "--output-dir", tmpdir, "--module-name", "test_tools"],
                capture_output=True,
                text=True
            )

            assert result.returncode == 0

            module_path = Path(tmpdir) / "test_tools.py"
            spec = importlib.util.spec_from_file_location("test_tools", module_path)
            module = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(module)

            # Test function signature
            sig = inspect.signature(module.generate_tools)
            params = list(sig.parameters.keys())
            assert "server_base_url" in params

            # Test function returns list
            result = module.generate_tools("https://test.example.com")
            assert isinstance(result, list)

            # Each item should be a CreateFunctionToolDto (we'll test duck typing)
            for item in result:
                assert hasattr(item, "function")
                assert hasattr(item, "server")

    def test_register_tools_function_contract(self):
        """Test register_tools function signature and behavior."""
        with tempfile.TemporaryDirectory() as tmpdir:
            result = subprocess.run(
                ["uv", "run", "codegen", "--output-dir", tmpdir, "--module-name", "test_tools"],
                capture_output=True,
                text=True
            )

            assert result.returncode == 0

            module_path = Path(tmpdir) / "test_tools.py"
            spec = importlib.util.spec_from_file_location("test_tools", module_path)
            module = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(module)

            # Test function signature
            sig = inspect.signature(module.register_tools)
            params = list(sig.parameters.keys())
            assert "api_key" in params
            assert "server_base_url" in params
            assert "timeout" in params

            # Test function is async
            assert inspect.iscoroutinefunction(module.register_tools)

    def test_get_tool_metadata_function_contract(self):
        """Test get_tool_metadata function signature and behavior."""
        with tempfile.TemporaryDirectory() as tmpdir:
            result = subprocess.run(
                ["uv", "run", "codegen", "--output-dir", tmpdir, "--module-name", "test_tools"],
                capture_output=True,
                text=True
            )

            assert result.returncode == 0

            module_path = Path(tmpdir) / "test_tools.py"
            spec = importlib.util.spec_from_file_location("test_tools", module_path)
            module = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(module)

            # Test function signature
            sig = inspect.signature(module.get_tool_metadata)
            assert len(sig.parameters) == 0

            # Test function returns list of dicts
            result = module.get_tool_metadata()
            assert isinstance(result, list)

            for item in result:
                assert isinstance(item, dict)
                # Test required schema fields
                assert "name" in item
                assert "description" in item
                assert "parameters" in item
                assert "module_path" in item

    def test_tool_metadata_constant_structure(self):
        """Test TOOL_METADATA constant has correct structure."""
        with tempfile.TemporaryDirectory() as tmpdir:
            result = subprocess.run(
                ["uv", "run", "codegen", "--output-dir", tmpdir, "--module-name", "test_tools"],
                capture_output=True,
                text=True
            )

            assert result.returncode == 0

            module_path = Path(tmpdir) / "test_tools.py"
            spec = importlib.util.spec_from_file_location("test_tools", module_path)
            module = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(module)

            # Test TOOL_METADATA structure
            metadata = module.TOOL_METADATA
            assert isinstance(metadata, list)

            for item in metadata:
                assert isinstance(item, dict)
                # Test required fields per contract
                assert "name" in item
                assert "description" in item
                assert "parameters" in item
                assert "endpoint_path" in item
                assert "original_function_name" in item
                assert "module_path" in item

                # Test parameter schema structure
                params = item["parameters"]
                assert "type" in params
                assert params["type"] == "object"
                assert "properties" in params

    def test_generated_module_imports(self):
        """Test that generated module has correct imports."""
        with tempfile.TemporaryDirectory() as tmpdir:
            result = subprocess.run(
                ["uv", "run", "codegen", "--output-dir", tmpdir, "--module-name", "test_tools"],
                capture_output=True,
                text=True
            )

            assert result.returncode == 0

            module_path = Path(tmpdir) / "test_tools.py"

            # Parse the file to check imports
            with open(module_path, 'r') as f:
                content = f.read()
                tree = ast.parse(content)

            imports = []
            for node in ast.walk(tree):
                if isinstance(node, ast.Import):
                    imports.extend([alias.name for alias in node.names])
                elif isinstance(node, ast.ImportFrom):
                    module_name = node.module or ""
                    imports.extend([f"{module_name}.{alias.name}" for alias in node.names])

            # Test required imports are present
            required_imports = [
                "typing",
                "vapi",
                "vapi.types.open_ai_function",
                "vapi.types.server",
                "asyncio",
                "datetime"
            ]

            for required_import in required_imports:
                assert any(required_import in imp for imp in imports), f"Missing import: {required_import}"

    def test_generated_code_syntax_valid(self):
        """Test that generated code is syntactically valid Python."""
        with tempfile.TemporaryDirectory() as tmpdir:
            result = subprocess.run(
                ["uv", "run", "codegen", "--output-dir", tmpdir, "--module-name", "test_tools"],
                capture_output=True,
                text=True
            )

            assert result.returncode == 0

            module_path = Path(tmpdir) / "test_tools.py"

            # Test syntax by parsing
            with open(module_path, 'r') as f:
                content = f.read()

            try:
                ast.parse(content)
            except SyntaxError as e:
                pytest.fail(f"Generated code has syntax error: {e}")

    def test_generate_tools_server_url_handling(self):
        """Test generate_tools handles different server URL formats."""
        with tempfile.TemporaryDirectory() as tmpdir:
            result = subprocess.run(
                ["uv", "run", "codegen", "--output-dir", tmpdir, "--module-name", "test_tools"],
                capture_output=True,
                text=True
            )

            assert result.returncode == 0

            module_path = Path(tmpdir) / "test_tools.py"
            spec = importlib.util.spec_from_file_location("test_tools", module_path)
            module = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(module)

            # Test with different URL formats
            test_urls = [
                "https://api.example.com",
                "https://api.example.com/",
                "http://localhost:8000",
                "http://127.0.0.1:8000/"
            ]

            for url in test_urls:
                tools = module.generate_tools(url)
                assert isinstance(tools, list)

    def test_generated_module_no_external_deps(self):
        """Test that generated module only uses allowed dependencies."""
        with tempfile.TemporaryDirectory() as tmpdir:
            result = subprocess.run(
                ["uv", "run", "codegen", "--output-dir", tmpdir, "--module-name", "test_tools"],
                capture_output=True,
                text=True
            )

            assert result.returncode == 0

            module_path = Path(tmpdir) / "test_tools.py"

            # Parse imports
            with open(module_path, 'r') as f:
                content = f.read()
                tree = ast.parse(content)

            external_imports = []
            for node in ast.walk(tree):
                if isinstance(node, ast.Import):
                    external_imports.extend([alias.name for alias in node.names])
                elif isinstance(node, ast.ImportFrom):
                    if node.module:
                        external_imports.append(node.module.split('.')[0])

            # Only allow standard library and vapi-server-sdk
            allowed_imports = {
                "typing", "asyncio", "datetime", "os", "logging",
                "vapi"
            }

            for imp in external_imports:
                root_import = imp.split('.')[0]
                assert root_import in allowed_imports, f"Unexpected external import: {imp}"

    def test_tool_metadata_consistency(self):
        """Test that TOOL_METADATA and generated tools are consistent."""
        with tempfile.TemporaryDirectory() as tmpdir:
            result = subprocess.run(
                ["uv", "run", "codegen", "--output-dir", tmpdir, "--module-name", "test_tools"],
                capture_output=True,
                text=True
            )

            assert result.returncode == 0

            module_path = Path(tmpdir) / "test_tools.py"
            spec = importlib.util.spec_from_file_location("test_tools", module_path)
            module = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(module)

            metadata = module.get_tool_metadata()
            tools = module.generate_tools("https://test.example.com")

            # Should have same number of items
            assert len(metadata) == len(tools)

            # Each metadata item should correspond to a tool
            for i, meta in enumerate(metadata):
                tool = tools[i]
                assert tool.function.name == meta["name"]
                assert tool.function.description == meta["description"]
                assert tool.function.parameters == meta["parameters"]