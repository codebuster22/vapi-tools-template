"""Metadata extraction service to parse function signatures and decorators.

This service provides utilities for extracting detailed metadata from functions,
including signature analysis, type hint processing, and docstring parsing.
"""

import inspect
import ast
from typing import Dict, Any, List, Optional, Callable, get_type_hints, Union
from pathlib import Path
import logging
from docstring_parser import parse as parse_docstring

from ..models.metadata import VapiFunctionMetadata

logger = logging.getLogger(__name__)


class MetadataExtractionService:
    """Service for extracting detailed metadata from Python functions."""

    @staticmethod
    def extract_signature_metadata(func: Callable) -> Dict[str, Any]:
        """Extract metadata from function signature.

        Args:
            func: Function to analyze

        Returns:
            Dictionary containing signature metadata
        """
        try:
            signature = inspect.signature(func)
            metadata = {
                "name": func.__name__,
                "parameters": {},
                "return_type": None,
                "is_async": inspect.iscoroutinefunction(func)
            }

            # Extract parameter information
            for param_name, param in signature.parameters.items():
                param_info = {
                    "name": param_name,
                    "annotation": param.annotation,
                    "default": param.default,
                    "has_default": param.default != inspect.Parameter.empty,
                    "kind": param.kind.name
                }

                # Process parameter type
                if param.annotation != inspect.Parameter.empty:
                    param_info["type_str"] = str(param.annotation)
                    param_info["python_type"] = param.annotation
                else:
                    param_info["type_str"] = "Any"
                    param_info["python_type"] = Any

                metadata["parameters"][param_name] = param_info

            # Extract return type
            if signature.return_annotation != inspect.Signature.empty:
                metadata["return_type"] = signature.return_annotation
                metadata["return_type_str"] = str(signature.return_annotation)

            return metadata

        except Exception as e:
            logger.error(f"Error extracting signature metadata for {func.__name__}: {e}")
            return {"name": func.__name__, "parameters": {}, "error": str(e)}

    @staticmethod
    def extract_docstring_metadata(func: Callable) -> Dict[str, Any]:
        """Extract metadata from function docstring.

        Args:
            func: Function with docstring

        Returns:
            Dictionary containing docstring metadata
        """
        try:
            docstring = inspect.getdoc(func)
            if not docstring:
                return {
                    "description": f"Function: {func.__name__}",
                    "parameters": {},
                    "returns": None,
                    "raises": []
                }

            # Parse docstring using docstring_parser
            parsed = parse_docstring(docstring)

            metadata = {
                "description": "",
                "parameters": {},
                "returns": None,
                "raises": []
            }

            # Build description
            description_parts = []
            if parsed.short_description:
                description_parts.append(parsed.short_description)
            if parsed.long_description:
                description_parts.append(parsed.long_description)

            metadata["description"] = "\n\n".join(description_parts) if description_parts else f"Function: {func.__name__}"

            # Extract parameter descriptions
            if parsed.params:
                for param in parsed.params:
                    metadata["parameters"][param.arg_name] = {
                        "description": param.description or f"Parameter: {param.arg_name}",
                        "type_name": param.type_name,
                        "is_optional": param.is_optional
                    }

            # Extract return information
            if parsed.returns:
                metadata["returns"] = {
                    "description": parsed.returns.description,
                    "type_name": parsed.returns.type_name
                }

            # Extract exception information
            if parsed.raises:
                for raises in parsed.raises:
                    metadata["raises"].append({
                        "exception": raises.type_name,
                        "description": raises.description
                    })

            return metadata

        except Exception as e:
            logger.error(f"Error extracting docstring metadata for {func.__name__}: {e}")
            return {
                "description": f"Function: {func.__name__}",
                "parameters": {},
                "error": str(e)
            }

    @staticmethod
    def extract_type_hints(func: Callable) -> Dict[str, Any]:
        """Extract type hints from function.

        Args:
            func: Function to analyze

        Returns:
            Dictionary mapping parameter names to type information
        """
        try:
            type_hints = get_type_hints(func)
            processed_hints = {}

            for name, hint in type_hints.items():
                processed_hints[name] = {
                    "type": hint,
                    "type_str": str(hint),
                    "is_optional": MetadataExtractionService._is_optional_type(hint),
                    "base_type": MetadataExtractionService._get_base_type(hint)
                }

            return processed_hints

        except Exception as e:
            logger.error(f"Error extracting type hints for {func.__name__}: {e}")
            return {}

    @staticmethod
    def _is_optional_type(type_hint: Any) -> bool:
        """Check if type hint represents an optional type.

        Args:
            type_hint: Type hint to check

        Returns:
            True if type is Optional[T] or Union[T, None]
        """
        # Handle Union types
        if hasattr(type_hint, '__origin__') and type_hint.__origin__ is Union:
            args = type_hint.__args__
            return type(None) in args

        return False

    @staticmethod
    def _get_base_type(type_hint: Any) -> Any:
        """Get base type from potentially complex type hint.

        Args:
            type_hint: Type hint to process

        Returns:
            Base type (e.g., str from Optional[str])
        """
        # Handle Optional/Union types
        if hasattr(type_hint, '__origin__') and type_hint.__origin__ is Union:
            args = type_hint.__args__
            # Return first non-None type
            for arg in args:
                if arg != type(None):
                    return arg

        # Handle List, Dict, etc.
        if hasattr(type_hint, '__origin__'):
            return type_hint.__origin__

        return type_hint

    @staticmethod
    def merge_function_metadata(
        func: Callable,
        signature_meta: Optional[Dict[str, Any]] = None,
        docstring_meta: Optional[Dict[str, Any]] = None,
        type_hints: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """Merge metadata from different sources into unified structure.

        Args:
            func: Function being analyzed
            signature_meta: Signature metadata (optional)
            docstring_meta: Docstring metadata (optional)
            type_hints: Type hints metadata (optional)

        Returns:
            Merged metadata dictionary
        """
        # Extract metadata if not provided
        if signature_meta is None:
            signature_meta = MetadataExtractionService.extract_signature_metadata(func)

        if docstring_meta is None:
            docstring_meta = MetadataExtractionService.extract_docstring_metadata(func)

        if type_hints is None:
            type_hints = MetadataExtractionService.extract_type_hints(func)

        # Build merged metadata
        merged = {
            "name": signature_meta.get("name", func.__name__),
            "description": docstring_meta.get("description", f"Function: {func.__name__}"),
            "is_async": signature_meta.get("is_async", False),
            "parameters": {},
            "return_type": signature_meta.get("return_type"),
            "return_description": None
        }

        # Add return description if available
        if docstring_meta.get("returns"):
            merged["return_description"] = docstring_meta["returns"]["description"]

        # Merge parameter information
        sig_params = signature_meta.get("parameters", {})
        doc_params = docstring_meta.get("parameters", {})

        for param_name, sig_info in sig_params.items():
            param_metadata = {
                "name": param_name,
                "type": sig_info.get("python_type", Any),
                "type_str": sig_info.get("type_str", "Any"),
                "has_default": sig_info.get("has_default", False),
                "default_value": sig_info.get("default"),
                "description": doc_params.get(param_name, {}).get("description", f"Parameter: {param_name}"),
                "is_required": not sig_info.get("has_default", False)
            }

            # Add type hint information if available
            if param_name in type_hints:
                hint_info = type_hints[param_name]
                param_metadata.update({
                    "is_optional": hint_info["is_optional"],
                    "base_type": hint_info["base_type"]
                })

            merged["parameters"][param_name] = param_metadata

        return merged

    @staticmethod
    def extract_module_metadata(file_path: Path) -> Dict[str, Any]:
        """Extract metadata from a Python module file.

        Args:
            file_path: Path to Python file

        Returns:
            Dictionary containing module metadata
        """
        try:
            metadata = {
                "file_path": str(file_path),
                "module_name": file_path.stem,
                "docstring": None,
                "functions": [],
                "classes": [],
                "imports": [],
                "has_vapi_functions": False
            }

            # Read and parse file
            with open(file_path, 'r', encoding='utf-8') as f:
                content = f.read()

            tree = ast.parse(content)

            # Extract module docstring
            if (ast.get_docstring(tree)):
                metadata["docstring"] = ast.get_docstring(tree)

            # Walk AST to find functions, classes, imports
            for node in ast.walk(tree):
                if isinstance(node, ast.FunctionDef):
                    func_info = {
                        "name": node.name,
                        "line_number": node.lineno,
                        "is_async": isinstance(node, ast.AsyncFunctionDef),
                        "decorators": [MetadataExtractionService._get_decorator_name(d) for d in node.decorator_list],
                        "has_vapi_decorator": any("vapi_function" in MetadataExtractionService._get_decorator_name(d)
                                                  for d in node.decorator_list)
                    }
                    metadata["functions"].append(func_info)

                    if func_info["has_vapi_decorator"]:
                        metadata["has_vapi_functions"] = True

                elif isinstance(node, ast.ClassDef):
                    class_info = {
                        "name": node.name,
                        "line_number": node.lineno,
                        "decorators": [MetadataExtractionService._get_decorator_name(d) for d in node.decorator_list],
                        "methods": []
                    }

                    # Extract method information
                    for item in node.body:
                        if isinstance(item, ast.FunctionDef):
                            method_info = {
                                "name": item.name,
                                "line_number": item.lineno,
                                "decorators": [MetadataExtractionService._get_decorator_name(d) for d in item.decorator_list],
                                "has_vapi_decorator": any("vapi_function" in MetadataExtractionService._get_decorator_name(d)
                                                          for d in item.decorator_list)
                            }
                            class_info["methods"].append(method_info)

                            if method_info["has_vapi_decorator"]:
                                metadata["has_vapi_functions"] = True

                    metadata["classes"].append(class_info)

                elif isinstance(node, (ast.Import, ast.ImportFrom)):
                    if isinstance(node, ast.Import):
                        for alias in node.names:
                            metadata["imports"].append({
                                "type": "import",
                                "name": alias.name,
                                "alias": alias.asname,
                                "line_number": node.lineno
                            })
                    else:  # ast.ImportFrom
                        for alias in node.names:
                            metadata["imports"].append({
                                "type": "from_import",
                                "module": node.module,
                                "name": alias.name,
                                "alias": alias.asname,
                                "line_number": node.lineno
                            })

            return metadata

        except Exception as e:
            logger.error(f"Error extracting module metadata from {file_path}: {e}")
            return {
                "file_path": str(file_path),
                "error": str(e),
                "has_vapi_functions": False
            }

    @staticmethod
    def _get_decorator_name(decorator: ast.AST) -> str:
        """Extract decorator name from AST node.

        Args:
            decorator: AST decorator node

        Returns:
            String name of the decorator
        """
        if isinstance(decorator, ast.Name):
            return decorator.id
        elif isinstance(decorator, ast.Call):
            if isinstance(decorator.func, ast.Name):
                return decorator.func.id
            elif isinstance(decorator.func, ast.Attribute):
                return f"{decorator.func.value.id}.{decorator.func.attr}" if hasattr(decorator.func.value, 'id') else decorator.func.attr
        elif isinstance(decorator, ast.Attribute):
            return f"{decorator.value.id}.{decorator.attr}" if hasattr(decorator.value, 'id') else decorator.attr

        return str(decorator)

    @staticmethod
    def validate_vapi_function_metadata(metadata: Dict[str, Any]) -> List[str]:
        """Validate metadata for vapi function compatibility.

        Args:
            metadata: Function metadata to validate

        Returns:
            List of validation errors (empty if valid)
        """
        errors = []

        # Check required fields
        if not metadata.get("name"):
            errors.append("Function name is required")

        if not metadata.get("description"):
            errors.append("Function description is required")

        # Validate parameter metadata
        parameters = metadata.get("parameters", {})
        for param_name, param_info in parameters.items():
            if not param_info.get("description"):
                errors.append(f"Parameter '{param_name}' missing description")

            param_type = param_info.get("type_str", "")
            if not param_type or param_type == "Any":
                errors.append(f"Parameter '{param_name}' should have explicit type hint")

        return errors