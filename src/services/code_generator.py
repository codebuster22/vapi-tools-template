"""Code generation engine to create Python modules with tool registration code.

This service generates Python modules containing CreateFunctionToolDto objects
and registration functions based on discovered @vapi_function decorators.
"""

import json
from pathlib import Path
from typing import List, Dict, Any, Optional
from datetime import datetime
import logging

from ..models.metadata import VapiFunctionMetadata
from ..models.config import EnvironmentConfig
from .templates import ModuleTemplateSystem

logger = logging.getLogger(__name__)


class CodeGenerationEngine:
    """Engine for generating Python modules with tool registration code."""

    def __init__(self, config: EnvironmentConfig):
        """Initialize the code generation engine.

        Args:
            config: Environment configuration with output settings
        """
        self.config = config
        self.template_system = ModuleTemplateSystem()
        self.generated_metadata: List[Dict[str, Any]] = []

    def generate_tools_module(
        self,
        functions: List[VapiFunctionMetadata],
        server_base_url: Optional[str] = None,
        module_name: str = "generated_tools"
    ) -> Path:
        """Generate Python module with tool registration code.

        Args:
            functions: List of discovered vapi functions
            server_base_url: Base URL for webhook endpoints
            module_name: Name of generated module

        Returns:
            Path to generated module file
        """
        logger.info(f"Generating tools module: {module_name}")
        logger.info(f"Server base URL: {server_base_url}")
        logger.info(f"Processing {len(functions)} functions")

        # Prepare metadata for template
        self.generated_metadata = self._prepare_function_metadata(functions, server_base_url)

        # Generate module content
        module_content = self._generate_module_content(
            module_name=module_name,
            server_base_url=server_base_url,
            metadata=self.generated_metadata
        )

        # Write module to file
        output_file = self._write_module_file(module_content, module_name)

        logger.info(f"Generated module written to: {output_file}")
        return output_file

    def _prepare_function_metadata(
        self,
        functions: List[VapiFunctionMetadata],
        server_base_url: Optional[str]
    ) -> List[Dict[str, Any]]:
        """Prepare function metadata for code generation.

        Args:
            functions: List of vapi functions
            server_base_url: Base URL for webhooks

        Returns:
            List of metadata dictionaries ready for template rendering
        """
        metadata_list = []

        for func in functions:
            # Convert to dictionary format
            func_dict = func.to_dict()

            # Add endpoint path
            endpoint_path = func.endpoint_path
            func_dict["endpoint_path"] = endpoint_path

            # Add webhook URL if server URL provided
            if server_base_url:
                func_dict["webhook_url"] = f"{server_base_url.rstrip('/')}{endpoint_path}"

            # Ensure parameters are properly formatted for OpenAI
            if "parameters" not in func_dict or not func_dict["parameters"]:
                func_dict["parameters"] = {
                    "type": "object",
                    "properties": {},
                    "required": []
                }

            metadata_list.append(func_dict)

        return metadata_list

    def _generate_module_content(
        self,
        module_name: str,
        server_base_url: Optional[str],
        metadata: List[Dict[str, Any]]
    ) -> str:
        """Generate the complete module content.

        Args:
            module_name: Name of the module
            server_base_url: Base URL for webhooks
            metadata: Function metadata

        Returns:
            Generated Python module content
        """
        # Template context
        context = {
            "module_name": module_name,
            "server_base_url": server_base_url,
            "metadata": metadata,
            "generated_at": datetime.now().isoformat(),
            "function_count": len(metadata),
            "has_functions": len(metadata) > 0
        }

        # Generate content using template system
        return self.template_system.render_tools_module(context)

    def _write_module_file(self, content: str, module_name: str) -> Path:
        """Write generated content to module file.

        Args:
            content: Generated Python code
            module_name: Name of module file

        Returns:
            Path to written file
        """
        # Ensure output directory exists
        self.config.output_dir.mkdir(parents=True, exist_ok=True)

        # Create file path
        output_file = self.config.output_dir / f"{module_name}.py"

        # Write content
        with open(output_file, 'w', encoding='utf-8') as f:
            f.write(content)

        logger.debug(f"Written {len(content)} characters to {output_file}")
        return output_file

    def generate_metadata_file(
        self,
        module_name: str = "generated_tools",
        format_type: str = "json"
    ) -> Path:
        """Generate metadata file with function information.

        Args:
            module_name: Base name for metadata file
            format_type: Format for metadata (json, yaml)

        Returns:
            Path to generated metadata file
        """
        if format_type == "json":
            filename = f"{module_name}_metadata.json"
            content = json.dumps(self.generated_metadata, indent=2, ensure_ascii=False)
        else:
            raise ValueError(f"Unsupported format type: {format_type}")

        # Write metadata file
        metadata_file = self.config.output_dir / filename
        with open(metadata_file, 'w', encoding='utf-8') as f:
            f.write(content)

        logger.info(f"Generated metadata file: {metadata_file}")
        return metadata_file

    def get_generation_summary(self) -> Dict[str, Any]:
        """Get summary of code generation results.

        Returns:
            Dictionary with generation statistics and info
        """
        return {
            "functions_processed": len(self.generated_metadata),
            "output_directory": str(self.config.output_dir),
            "generated_at": datetime.now().isoformat(),
            "functions": [
                {
                    "name": func["name"],
                    "description": func["description"],
                    "endpoint_path": func["endpoint_path"],
                    "parameter_count": len(func["parameters"].get("properties", {}))
                }
                for func in self.generated_metadata
            ]
        }

    def validate_generated_code(self, module_path: Path) -> List[str]:
        """Validate generated code for syntax and imports.

        Args:
            module_path: Path to generated module

        Returns:
            List of validation errors (empty if valid)
        """
        errors = []

        try:
            # Check file exists
            if not module_path.exists():
                return ["Generated module file does not exist"]

            # Read content
            with open(module_path, 'r', encoding='utf-8') as f:
                content = f.read()

            # Basic syntax validation
            import ast
            try:
                ast.parse(content)
            except SyntaxError as e:
                errors.append(f"Syntax error in generated code: {e}")

            # Check for required imports
            required_imports = [
                "from typing import List, Dict, Any, Optional",
                "from vapi import Vapi, CreateFunctionToolDto",
                "from vapi.types.open_ai_function import OpenAiFunction",
                "from vapi.types.server import Server"
            ]

            for required_import in required_imports:
                if required_import not in content:
                    errors.append(f"Missing required import: {required_import}")

            # Check for required functions
            required_functions = ["generate_tools", "register_tools", "get_tool_metadata"]
            for func_name in required_functions:
                if f"def {func_name}" not in content:
                    errors.append(f"Missing required function: {func_name}")

            # Check for TOOL_METADATA constant
            if "TOOL_METADATA = [" not in content:
                errors.append("Missing TOOL_METADATA constant")

        except Exception as e:
            errors.append(f"Error validating generated code: {e}")

        return errors

    def cleanup_generated_files(self) -> None:
        """Clean up previously generated files in output directory."""
        try:
            if self.config.output_dir.exists():
                for file_path in self.config.output_dir.glob("*.py"):
                    if file_path.name.startswith("generated_"):
                        file_path.unlink()
                        logger.debug(f"Removed old generated file: {file_path}")

                for file_path in self.config.output_dir.glob("*_metadata.json"):
                    file_path.unlink()
                    logger.debug(f"Removed old metadata file: {file_path}")

        except Exception as e:
            logger.warning(f"Error cleaning up generated files: {e}")


class CodeGenerationError(Exception):
    """Exception raised during code generation process."""

    def __init__(self, message: str, details: Optional[Dict[str, Any]] = None):
        super().__init__(message)
        self.details = details or {}


class CodeGenerationStats:
    """Statistics tracking for code generation process."""

    def __init__(self):
        self.start_time: Optional[datetime] = None
        self.end_time: Optional[datetime] = None
        self.functions_processed = 0
        self.files_generated = 0
        self.errors: List[str] = []

    def start(self) -> None:
        """Mark generation start time."""
        self.start_time = datetime.now()

    def finish(self) -> None:
        """Mark generation end time."""
        self.end_time = datetime.now()

    @property
    def duration(self) -> Optional[float]:
        """Get generation duration in seconds."""
        if self.start_time and self.end_time:
            return (self.end_time - self.start_time).total_seconds()
        return None

    def add_error(self, error: str) -> None:
        """Add an error to the statistics."""
        self.errors.append(error)

    def to_dict(self) -> Dict[str, Any]:
        """Convert stats to dictionary."""
        return {
            "start_time": self.start_time.isoformat() if self.start_time else None,
            "end_time": self.end_time.isoformat() if self.end_time else None,
            "duration_seconds": self.duration,
            "functions_processed": self.functions_processed,
            "files_generated": self.files_generated,
            "error_count": len(self.errors),
            "errors": self.errors
        }