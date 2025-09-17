"""CLI argument validation and parsing utilities.

This module provides validation functions for command-line arguments
including URL validation, path checks, and parameter constraints.
"""

import os
import re
from pathlib import Path
from typing import Optional, List, Tuple, Dict, Any
from urllib.parse import urlparse
import argparse



class ValidationError(Exception):
    """Exception raised for validation errors."""

    def __init__(self, message: str, field: Optional[str] = None):
        super().__init__(message)
        self.field = field


class CLIValidator:
    """Validator for CLI arguments and configuration."""

    @staticmethod
    def validate_output_dir(output_dir: str) -> Path:
        """Validate and normalize output directory path.

        Args:
            output_dir: Directory path string

        Returns:
            Validated Path object

        Raises:
            ValidationError: If directory is invalid or not writable
        """
        if not output_dir or not output_dir.strip():
            raise ValidationError("Output directory cannot be empty", "output_dir")

        path = Path(output_dir.strip()).resolve()

        # Create directory if it doesn't exist
        try:
            path.mkdir(parents=True, exist_ok=True)
        except Exception as e:
            raise ValidationError(f"Cannot create output directory '{path}': {e}", "output_dir")

        # Check if directory is writable
        if not path.is_dir():
            raise ValidationError(f"Output path '{path}' is not a directory", "output_dir")

        # Test write permissions
        test_file = path / ".write_test"
        try:
            test_file.write_text("test")
            test_file.unlink()
        except Exception:
            raise ValidationError(f"Output directory '{path}' is not writable", "output_dir")

        return path

    @staticmethod
    def validate_scan_path(scan_path: str) -> Path:
        """Validate scan path for Python modules.

        Args:
            scan_path: Path to scan for functions

        Returns:
            Validated Path object

        Raises:
            ValidationError: If path doesn't exist or is not accessible
        """
        if not scan_path or not scan_path.strip():
            raise ValidationError("Scan path cannot be empty", "scan_path")

        path = Path(scan_path.strip()).resolve()

        if not path.exists():
            raise ValidationError(f"Scan path '{path}' does not exist", "scan_path")

        if not path.is_dir():
            raise ValidationError(f"Scan path '{path}' is not a directory", "scan_path")

        # Check if path is readable
        if not os.access(path, os.R_OK):
            raise ValidationError(f"Scan path '{path}' is not readable", "scan_path")

        return path

    @staticmethod
    def validate_server_url(server_url: str, allow_localhost: bool = True) -> str:
        """Validate server URL format and accessibility.

        Args:
            server_url: URL to validate
            allow_localhost: Whether to allow localhost URLs

        Returns:
            Validated and normalized URL

        Raises:
            ValidationError: If URL is invalid
        """
        if not server_url or not server_url.strip():
            raise ValidationError("Server URL cannot be empty", "server_url")

        url = server_url.strip()

        try:
            parsed = urlparse(url)

            if not parsed.scheme:
                raise ValidationError("Server URL must include protocol (http:// or https://)", "server_url")

            if parsed.scheme not in ['http', 'https']:
                raise ValidationError("Server URL must use HTTP or HTTPS protocol", "server_url")

            if not parsed.netloc:
                raise ValidationError("Server URL must include hostname", "server_url")

            # Check localhost restrictions
            if not allow_localhost:
                localhost_patterns = ['localhost', '127.0.0.1', '0.0.0.0']
                if any(pattern in parsed.netloc.lower() for pattern in localhost_patterns):
                    raise ValidationError("Localhost URLs not allowed in this context", "server_url")

            # Normalize URL (remove trailing slash)
            return url.rstrip('/')

        except ValidationError:
            raise
        except Exception as e:
            raise ValidationError(f"Invalid server URL format: {e}", "server_url")

    @staticmethod
    def validate_api_key(api_key: str) -> str:
        """Validate Vapi API key format.

        Args:
            api_key: API key to validate

        Returns:
            Validated API key

        Raises:
            ValidationError: If API key is invalid
        """
        if not api_key or not api_key.strip():
            raise ValidationError("API key cannot be empty", "api_key")

        key = api_key.strip()

        # Basic format validation
        if len(key) < 10:
            raise ValidationError("API key appears too short to be valid", "api_key")

        # Check for common invalid patterns
        if key.lower() in ['test', 'example', 'placeholder', 'your_key_here']:
            raise ValidationError("API key appears to be a placeholder", "api_key")

        return key

    @staticmethod
    def validate_port(port: int) -> int:
        """Validate port number.

        Args:
            port: Port number to validate

        Returns:
            Validated port number

        Raises:
            ValidationError: If port is invalid
        """
        if not isinstance(port, int):
            raise ValidationError("Port must be an integer", "port")

        if not (1024 <= port <= 65535):
            raise ValidationError("Port must be between 1024 and 65535", "port")

        return port

    @staticmethod
    def validate_timeout(timeout: int) -> int:
        """Validate timeout value.

        Args:
            timeout: Timeout in seconds

        Returns:
            Validated timeout

        Raises:
            ValidationError: If timeout is invalid
        """
        if not isinstance(timeout, int):
            raise ValidationError("Timeout must be an integer", "timeout")

        if timeout <= 0:
            raise ValidationError("Timeout must be greater than 0", "timeout")

        if timeout > 300:  # 5 minutes max
            raise ValidationError("Timeout cannot exceed 300 seconds (5 minutes)", "timeout")

        return timeout

    @staticmethod
    def validate_module_name(module_name: str) -> str:
        """Validate Python module name.

        Args:
            module_name: Module name to validate

        Returns:
            Validated module name

        Raises:
            ValidationError: If module name is invalid
        """
        if not module_name or not module_name.strip():
            raise ValidationError("Module name cannot be empty", "module_name")

        name = module_name.strip()

        # Check Python identifier rules
        if not re.match(r'^[a-zA-Z_][a-zA-Z0-9_]*$', name):
            raise ValidationError(
                "Module name must be a valid Python identifier (start with letter/underscore, contain only letters/numbers/underscores)",
                "module_name"
            )

        # Check for Python keywords
        import keyword
        if keyword.iskeyword(name):
            raise ValidationError(f"Module name '{name}' is a Python keyword", "module_name")

        return name



class ArgumentParser:
    """Enhanced argument parser for CLI commands."""

    @staticmethod
    def create_codegen_parser() -> argparse.ArgumentParser:
        """Create argument parser for codegen command.

        Returns:
            Configured ArgumentParser
        """
        parser = argparse.ArgumentParser(
            description="Generate Python code with CreateFunctionToolDto objects from @vapi_function decorators",
            formatter_class=argparse.RawDescriptionHelpFormatter,
            epilog="""
Examples:
  codegen                                    # Use defaults
  codegen --output-dir ./tools               # Custom output directory
  codegen --module-name vapi_tools           # Custom module name
  codegen --server-url https://api.example.com  # Custom server URL
            """
        )

        parser.add_argument(
            "--output-dir",
            type=str,
            default="./generated",
            help="Directory to output generated code (default: ./generated)"
        )

        parser.add_argument(
            "--scan-path",
            type=str,
            default="./src",
            help="Path to scan for @vapi_function decorators (default: ./src)"
        )

        parser.add_argument(
            "--server-url",
            type=str,
            help="Base webhook server URL for generated tools"
        )

        parser.add_argument(
            "--module-name",
            type=str,
            default="generated_tools",
            help="Name of generated Python module (default: generated_tools)"
        )

        parser.add_argument(
            "--json",
            action="store_true",
            help="Output results in JSON format"
        )

        return parser

    @staticmethod
    def create_migrate_parser() -> argparse.ArgumentParser:
        """Create argument parser for migrate command.

        Returns:
            Configured ArgumentParser
        """
        parser = argparse.ArgumentParser(
            description="Generate code and register tools with Vapi platform",
            formatter_class=argparse.RawDescriptionHelpFormatter,
            epilog="""
Prerequisites:
  1. Start your webhook server first (localhost, ngrok tunnel, or production URL)
  2. Get the actual server URL where your webhook is accessible
  3. Run migrate with that URL

Examples:
  migrate --server-url https://abc123.ngrok.io --api-key your-vapi-key
  migrate --server-url https://api.yourdomain.com --api-key your-vapi-key
  migrate --server-url http://localhost:8000 --api-key your-vapi-key
            """
        )

        # Required server URL
        parser.add_argument(
            "--server-url",
            type=str,
            required=True,
            help="Server URL where your webhook is accessible (e.g., https://abc123.ngrok.io, https://api.yourdomain.com)"
        )

        # Required API key
        parser.add_argument(
            "--api-key",
            type=str,
            required=True,
            help="Vapi platform API key"
        )

        # Optional configuration
        parser.add_argument(
            "--output-dir",
            type=str,
            default="./generated",
            help="Directory for generated code (default: ./generated)"
        )

        parser.add_argument(
            "--timeout",
            type=int,
            default=30,
            help="Tool registration timeout in seconds (default: 30)"
        )

        parser.add_argument(
            "--scan-path",
            type=str,
            default="./src",
            help="Path to scan for @vapi_function decorators (default: ./src)"
        )

        parser.add_argument(
            "--json",
            action="store_true",
            help="Output results in JSON format"
        )

        return parser

    @staticmethod
    def validate_parsed_args(args: argparse.Namespace, command: str) -> Dict[str, Any]:
        """Validate parsed arguments and return normalized values.

        Args:
            args: Parsed arguments from argparse
            command: Command name ('codegen' or 'migrate')

        Returns:
            Dictionary of validated arguments

        Raises:
            ValidationError: If validation fails
        """
        validated = {}
        validator = CLIValidator()

        try:
            # Common validations
            validated["output_dir"] = validator.validate_output_dir(args.output_dir)
            validated["scan_path"] = validator.validate_scan_path(args.scan_path)

            if command == "codegen":
                # Codegen-specific validations
                validated["module_name"] = validator.validate_module_name(args.module_name)

                if args.server_url:
                    validated["server_url"] = validator.validate_server_url(args.server_url)
                else:
                    validated["server_url"] = None

                validated["json_output"] = args.json

            elif command == "migrate":
                # Migrate-specific validations (simplified)
                
                # Validate required server URL
                validated["server_url"] = validator.validate_server_url(args.server_url, allow_localhost=True)
                
                # Validate required API key
                validated["api_key"] = validator.validate_api_key(args.api_key)

                # Validate timeout
                validated["timeout"] = validator.validate_timeout(args.timeout)

                validated["json_output"] = args.json

            return validated

        except ValidationError as e:
            # Re-raise with command context
            raise ValidationError(f"Validation error in {command} command: {e}", e.field)


def get_env_with_validation(key: str, required: bool = False, validator_func: Optional[callable] = None) -> Optional[str]:
    """Get environment variable with optional validation.

    Args:
        key: Environment variable name
        required: Whether the variable is required
        validator_func: Optional validation function

    Returns:
        Environment variable value or None

    Raises:
        ValidationError: If variable is required but missing or validation fails
    """
    value = os.getenv(key)

    if required and not value:
        raise ValidationError(f"Required environment variable '{key}' is not set")

    if value and validator_func:
        try:
            return validator_func(value)
        except Exception as e:
            raise ValidationError(f"Invalid value for environment variable '{key}': {e}")

    return value