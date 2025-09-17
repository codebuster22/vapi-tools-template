"""Function discovery service to scan for @vapi_function decorators.

This service scans Python modules and packages to find functions decorated
with @vapi_function and extracts their metadata for code generation.
"""

import ast
import importlib
import importlib.util
import inspect
import sys
from pathlib import Path
from typing import List, Dict, Any, Optional, Callable, Set
import logging

from ..models.metadata import VapiFunctionMetadata

logger = logging.getLogger(__name__)


class FunctionDiscoveryService:
    """Service to discover and catalog @vapi_function decorated functions."""

    def __init__(self, scan_path: Path):
        """Initialize the discovery service.

        Args:
            scan_path: Root path to scan for Python modules
        """
        self.scan_path = Path(scan_path)
        self.discovered_functions: List[VapiFunctionMetadata] = []
        self._scanned_modules: Set[str] = set()

    def discover_vapi_functions(self) -> List[VapiFunctionMetadata]:
        """Discover all functions with @vapi_function decorator.

        Returns:
            List of VapiFunctionMetadata objects for discovered functions
        """
        logger.info(f"Starting function discovery in {self.scan_path}")

        if not self.scan_path.exists():
            raise ValueError(f"Scan path {self.scan_path} does not exist")

        if not self.scan_path.is_dir():
            raise ValueError(f"Scan path {self.scan_path} is not a directory")

        self.discovered_functions.clear()
        self._scanned_modules.clear()

        # Scan for Python files
        python_files = self._find_python_files(self.scan_path)
        logger.info(f"Found {len(python_files)} Python files to scan")

        # Process each file
        for file_path in python_files:
            try:
                self._scan_file(file_path)
            except Exception as e:
                logger.warning(f"Error scanning {file_path}: {e}")

        logger.info(f"Discovery complete: found {len(self.discovered_functions)} vapi functions")
        return self.discovered_functions.copy()

    def _find_python_files(self, directory: Path) -> List[Path]:
        """Find all Python files in directory and subdirectories.

        Args:
            directory: Directory to search

        Returns:
            List of Python file paths
        """
        python_files = []

        for item in directory.rglob("*.py"):
            # Skip __pycache__ directories
            if "__pycache__" in item.parts:
                continue

            # Skip files that start with . (hidden files)
            if item.name.startswith("."):
                continue

            # Skip test files (common patterns)
            if any(pattern in item.name for pattern in ["test_", "_test.py", "tests.py"]):
                continue

            python_files.append(item)

        return python_files

    def _scan_file(self, file_path: Path) -> None:
        """Scan a single Python file for @vapi_function decorators.

        Args:
            file_path: Path to Python file to scan
        """
        logger.debug(f"Scanning file: {file_path}")

        # First, do a quick AST scan to check if file contains vapi_function
        if not self._file_contains_vapi_decorator(file_path):
            logger.debug(f"No vapi_function decorators found in {file_path}")
            return

        # Get module name from file path
        try:
            module_name = self._get_module_name(file_path)
            if module_name in self._scanned_modules:
                logger.debug(f"Module {module_name} already scanned")
                return

            # Import the module to get the actual functions
            module = self._import_module(file_path, module_name)
            if module is None:
                return

            self._scanned_modules.add(module_name)

            # Scan for decorated functions in the module
            self._scan_module_functions(module, module_name)

        except Exception as e:
            logger.error(f"Error processing {file_path}: {e}")

    def _file_contains_vapi_decorator(self, file_path: Path) -> bool:
        """Quick check if file contains vapi_function decorator using AST.

        Args:
            file_path: Path to Python file

        Returns:
            True if file contains @vapi_function decorator
        """
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                content = f.read()

            # Quick string check first
            if 'vapi_function' not in content:
                return False

            # Parse AST to confirm decorator usage
            tree = ast.parse(content)

            for node in ast.walk(tree):
                if isinstance(node, ast.FunctionDef):
                    for decorator in node.decorator_list:
                        if self._is_vapi_function_decorator(decorator):
                            return True

            return False

        except Exception as e:
            logger.debug(f"Error checking {file_path} for decorators: {e}")
            return True  # If we can't parse, assume it might have decorators

    def _is_vapi_function_decorator(self, decorator: ast.AST) -> bool:
        """Check if AST decorator node is a vapi_function decorator.

        Args:
            decorator: AST decorator node

        Returns:
            True if this is a vapi_function decorator
        """
        if isinstance(decorator, ast.Name):
            return decorator.id == 'vapi_function'
        elif isinstance(decorator, ast.Call):
            if isinstance(decorator.func, ast.Name):
                return decorator.func.id == 'vapi_function'
            elif isinstance(decorator.func, ast.Attribute):
                return decorator.func.attr == 'vapi_function'

        return False

    def _get_module_name(self, file_path: Path) -> str:
        """Convert file path to Python module name.

        Args:
            file_path: Path to Python file

        Returns:
            Python module name (dot notation)
        """
        # Get relative path from scan path
        try:
            rel_path = file_path.relative_to(self.scan_path.parent)
        except ValueError:
            # File is not under scan path, use absolute approach
            rel_path = file_path

        # Convert path to module name
        parts = rel_path.parts
        if parts[-1].endswith('.py'):
            parts = parts[:-1] + (parts[-1][:-3],)  # Remove .py extension

        # Filter out __init__ modules
        if parts and parts[-1] == '__init__':
            parts = parts[:-1]

        return '.'.join(parts) if parts else file_path.stem

    def _import_module(self, file_path: Path, module_name: str) -> Optional[Any]:
        """Import a Python module from file path.

        Args:
            file_path: Path to Python file
            module_name: Module name for import

        Returns:
            Imported module object or None if import fails
        """
        try:
            # Use importlib to load module from file path
            spec = importlib.util.spec_from_file_location(module_name, file_path)
            if spec is None or spec.loader is None:
                logger.error(f"Could not create spec for {file_path}")
                return None

            module = importlib.util.module_from_spec(spec)

            # Add to sys.modules to handle internal imports
            sys.modules[module_name] = module

            # Execute the module
            spec.loader.exec_module(module)

            return module

        except Exception as e:
            logger.error(f"Error importing {file_path} as {module_name}: {e}")
            # Clean up sys.modules if we added it
            if module_name in sys.modules:
                del sys.modules[module_name]
            return None

    def _scan_module_functions(self, module: Any, module_name: str) -> None:
        """Scan module for functions with @vapi_function decorator.

        Args:
            module: Imported Python module
            module_name: Name of the module
        """
        logger.debug(f"Scanning functions in module: {module_name}")

        # Get all functions in the module
        for name, obj in inspect.getmembers(module, inspect.isfunction):
            if self._is_vapi_function(obj):
                try:
                    metadata = self._extract_function_metadata(obj, module_name)
                    self.discovered_functions.append(metadata)
                    logger.info(f"Found vapi function: {name} in {module_name}")
                except Exception as e:
                    logger.error(f"Error extracting metadata for {name} in {module_name}: {e}")

    def _is_vapi_function(self, func: Callable) -> bool:
        """Check if function has @vapi_function decorator.

        Args:
            func: Function to check

        Returns:
            True if function has _vapi_function attribute
        """
        return hasattr(func, '_vapi_function') and func._vapi_function is not None

    def _extract_function_metadata(self, func: Callable, module_name: str) -> VapiFunctionMetadata:
        """Extract VapiFunctionMetadata from decorated function.

        Args:
            func: Function with @vapi_function decorator
            module_name: Name of the module containing the function

        Returns:
            VapiFunctionMetadata object
        """
        vapi_func = func._vapi_function

        # Convert VapiFunction parameters to OpenAI schema format
        openai_parameters = {
            "type": "object",
            "properties": {},
            "required": []
        }

        if vapi_func.parameters:
            for param in vapi_func.parameters:
                param_schema = {
                    "type": param.param_type.value,
                    "description": param.description
                }

                # Add format if specified
                if param.format:
                    param_schema["format"] = param.format

                openai_parameters["properties"][param.name] = param_schema

                if param.required:
                    openai_parameters["required"].append(param.name)

        return VapiFunctionMetadata(
            name=vapi_func.name,
            description=vapi_func.description,
            parameters=openai_parameters,
            server_url=None,  # Will be set during generation
            original_function=func,
            module_path=module_name
        )

    def get_discovered_functions(self) -> List[VapiFunctionMetadata]:
        """Get list of discovered functions.

        Returns:
            List of discovered VapiFunctionMetadata objects
        """
        return self.discovered_functions.copy()

    def clear_discovered_functions(self) -> None:
        """Clear the list of discovered functions."""
        self.discovered_functions.clear()
        self._scanned_modules.clear()

    def get_function_count(self) -> int:
        """Get count of discovered functions.

        Returns:
            Number of discovered functions
        """
        return len(self.discovered_functions)

    def get_module_names(self) -> List[str]:
        """Get list of scanned module names.

        Returns:
            List of module names that were scanned
        """
        return list(self._scanned_modules)