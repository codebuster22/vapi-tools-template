"""Parameter schema generator for OpenAI function format.

This service converts Python type hints and function signatures into
OpenAI-compatible JSON schema format for tool registration.
"""

import inspect
from typing import Any, Dict, List, Union, Optional, get_origin, get_args
from datetime import datetime, date
from enum import Enum
import logging

logger = logging.getLogger(__name__)


class ParameterSchemaGenerator:
    """Generator for OpenAI-compatible parameter schemas."""

    # Type mapping from Python types to OpenAI schema types
    TYPE_MAPPING = {
        str: "string",
        int: "integer",
        float: "number",
        bool: "boolean",
        list: "array",
        List: "array",
        dict: "object",
        Dict: "object",
        datetime: "string",
        date: "string",
    }

    # Format hints for specific types
    FORMAT_MAPPING = {
        datetime: "date-time",
        date: "date",
    }

    @staticmethod
    def generate_parameter_schema(parameters: Dict[str, Any]) -> Dict[str, Any]:
        """Generate OpenAI function parameter schema from parameter metadata.

        Args:
            parameters: Dictionary of parameter metadata from function signature

        Returns:
            OpenAI-compatible parameter schema
        """
        schema = {
            "type": "object",
            "properties": {},
            "required": []
        }

        for param_name, param_info in parameters.items():
            try:
                # Generate schema for this parameter
                param_schema = ParameterSchemaGenerator._generate_param_schema(param_info)
                schema["properties"][param_name] = param_schema

                # Add to required if parameter has no default
                if param_info.get("is_required", not param_info.get("has_default", False)):
                    schema["required"].append(param_name)

            except Exception as e:
                logger.error(f"Error generating schema for parameter '{param_name}': {e}")
                # Fallback to basic string type
                schema["properties"][param_name] = {
                    "type": "string",
                    "description": param_info.get("description", f"Parameter: {param_name}")
                }

        return schema

    @staticmethod
    def _generate_param_schema(param_info: Dict[str, Any]) -> Dict[str, Any]:
        """Generate schema for a single parameter.

        Args:
            param_info: Parameter metadata

        Returns:
            OpenAI schema for the parameter
        """
        param_type = param_info.get("type", param_info.get("python_type", Any))
        description = param_info.get("description", f"Parameter: {param_info.get('name', 'unknown')}")

        # Start with basic schema
        schema = {
            "description": description
        }

        # Handle optional types and get base type
        base_type = ParameterSchemaGenerator._get_base_type(param_type)
        is_optional = param_info.get("is_optional", False) or param_info.get("has_default", False)

        # Generate type-specific schema
        type_schema = ParameterSchemaGenerator._get_type_schema(base_type)
        schema.update(type_schema)

        # Add default value if present
        default_value = param_info.get("default_value")
        if default_value is not None and default_value != inspect.Parameter.empty:
            try:
                # Only include JSON-serializable defaults
                if ParameterSchemaGenerator._is_json_serializable(default_value):
                    schema["default"] = default_value
            except Exception:
                # Skip non-serializable defaults
                pass

        # Add additional constraints based on type
        ParameterSchemaGenerator._add_type_constraints(schema, base_type, param_info)

        return schema

    @staticmethod
    def _get_base_type(type_hint: Any) -> Any:
        """Extract base type from complex type hints.

        Args:
            type_hint: Type hint to process

        Returns:
            Base type
        """
        # Handle None type
        if type_hint is type(None):
            return str  # Default fallback

        # Handle Union types (e.g., Optional[str] = Union[str, None])
        origin = get_origin(type_hint)
        if origin is Union:
            args = get_args(type_hint)
            # Return first non-None type
            for arg in args:
                if arg != type(None):
                    return ParameterSchemaGenerator._get_base_type(arg)

        # Handle generic types (List[str], Dict[str, int], etc.)
        if origin:
            return origin

        # Return the type itself
        return type_hint

    @staticmethod
    def _get_type_schema(param_type: Any) -> Dict[str, Any]:
        """Get basic schema for a parameter type.

        Args:
            param_type: Parameter type

        Returns:
            Basic type schema
        """
        # Handle direct type mapping
        if param_type in ParameterSchemaGenerator.TYPE_MAPPING:
            schema = {"type": ParameterSchemaGenerator.TYPE_MAPPING[param_type]}

            # Add format if available
            if param_type in ParameterSchemaGenerator.FORMAT_MAPPING:
                schema["format"] = ParameterSchemaGenerator.FORMAT_MAPPING[param_type]

            return schema

        # Handle generic types
        origin = get_origin(param_type)
        args = get_args(param_type)

        if origin is list or origin is List:
            schema = {"type": "array"}
            if args:
                # Add items schema for typed lists
                item_type = args[0]
                schema["items"] = ParameterSchemaGenerator._get_type_schema(item_type)
            return schema

        elif origin is dict or origin is Dict:
            schema = {"type": "object"}
            if len(args) == 2:
                # For Dict[str, ValueType], add additionalProperties
                value_type = args[1]
                schema["additionalProperties"] = ParameterSchemaGenerator._get_type_schema(value_type)
            return schema

        # Handle Enum types
        if inspect.isclass(param_type) and issubclass(param_type, Enum):
            return {
                "type": "string",
                "enum": [item.value for item in param_type]
            }

        # Handle string-based type hints
        if isinstance(param_type, str):
            return ParameterSchemaGenerator._parse_string_type(param_type)

        # Fallback to string for unknown types
        logger.debug(f"Unknown parameter type: {param_type}, defaulting to string")
        return {"type": "string"}

    @staticmethod
    def _parse_string_type(type_str: str) -> Dict[str, Any]:
        """Parse string representation of type hint.

        Args:
            type_str: String representation of type

        Returns:
            Schema for the type
        """
        type_str = type_str.lower()

        if "str" in type_str or "string" in type_str:
            return {"type": "string"}
        elif "int" in type_str or "integer" in type_str:
            return {"type": "integer"}
        elif "float" in type_str or "number" in type_str:
            return {"type": "number"}
        elif "bool" in type_str or "boolean" in type_str:
            return {"type": "boolean"}
        elif "list" in type_str or "array" in type_str:
            return {"type": "array"}
        elif "dict" in type_str or "object" in type_str:
            return {"type": "object"}
        else:
            return {"type": "string"}

    @staticmethod
    def _add_type_constraints(schema: Dict[str, Any], param_type: Any, param_info: Dict[str, Any]) -> None:
        """Add type-specific constraints to schema.

        Args:
            schema: Schema to modify
            param_type: Parameter type
            param_info: Parameter metadata
        """
        # Add constraints based on type
        if schema.get("type") == "string":
            # String constraints
            if "email" in param_info.get("description", "").lower():
                schema["format"] = "email"
            elif "url" in param_info.get("description", "").lower():
                schema["format"] = "uri"
            elif "uuid" in param_info.get("description", "").lower():
                schema["format"] = "uuid"

            # Add minLength for required strings
            if param_info.get("is_required", True) and "minLength" not in schema:
                schema["minLength"] = 1

        elif schema.get("type") == "integer":
            # Integer constraints
            if "positive" in param_info.get("description", "").lower():
                schema["minimum"] = 0
            elif "id" in param_info.get("name", "").lower():
                schema["minimum"] = 1

        elif schema.get("type") == "number":
            # Number constraints
            if "positive" in param_info.get("description", "").lower():
                schema["minimum"] = 0.0
            elif "percentage" in param_info.get("description", "").lower():
                schema["minimum"] = 0.0
                schema["maximum"] = 100.0

        elif schema.get("type") == "array":
            # Array constraints
            if param_info.get("is_required", True) and "minItems" not in schema:
                schema["minItems"] = 1

    @staticmethod
    def _is_json_serializable(value: Any) -> bool:
        """Check if value is JSON serializable.

        Args:
            value: Value to check

        Returns:
            True if value can be JSON serialized
        """
        try:
            import json
            json.dumps(value)
            return True
        except (TypeError, ValueError):
            return False

    @staticmethod
    def generate_schema_from_vapi_function(vapi_func: Any) -> Dict[str, Any]:
        """Generate schema directly from VapiFunction object.

        Args:
            vapi_func: VapiFunction object with parameter information

        Returns:
            OpenAI-compatible parameter schema
        """
        schema = {
            "type": "object",
            "properties": {},
            "required": []
        }

        if not hasattr(vapi_func, 'parameters') or not vapi_func.parameters:
            return schema

        for param in vapi_func.parameters:
            param_schema = {
                "type": param.param_type.value,
                "description": param.description or f"Parameter: {param.name}"
            }

            # Add format if specified
            if hasattr(param, 'format') and param.format:
                param_schema["format"] = param.format

            schema["properties"][param.name] = param_schema

            if param.required:
                schema["required"].append(param.name)

        return schema

    @staticmethod
    def validate_schema(schema: Dict[str, Any]) -> List[str]:
        """Validate OpenAI parameter schema.

        Args:
            schema: Schema to validate

        Returns:
            List of validation errors (empty if valid)
        """
        errors = []

        # Check required top-level fields
        if schema.get("type") != "object":
            errors.append("Schema must have 'type': 'object' at top level")

        if "properties" not in schema:
            errors.append("Schema must have 'properties' field")
        elif not isinstance(schema["properties"], dict):
            errors.append("Schema 'properties' must be a dictionary")

        # Validate each property
        properties = schema.get("properties", {})
        for prop_name, prop_schema in properties.items():
            if not isinstance(prop_schema, dict):
                errors.append(f"Property '{prop_name}' must be a dictionary")
                continue

            if "type" not in prop_schema:
                errors.append(f"Property '{prop_name}' must have 'type' field")

            if "description" not in prop_schema:
                errors.append(f"Property '{prop_name}' should have 'description' field")

            # Validate type values
            valid_types = ["string", "number", "integer", "boolean", "array", "object"]
            if prop_schema.get("type") not in valid_types:
                errors.append(f"Property '{prop_name}' has invalid type: {prop_schema.get('type')}")

        # Validate required field
        required = schema.get("required", [])
        if required and not isinstance(required, list):
            errors.append("Schema 'required' must be a list")
        elif required:
            for req_field in required:
                if req_field not in properties:
                    errors.append(f"Required field '{req_field}' not found in properties")

        return errors

    @staticmethod
    def optimize_schema(schema: Dict[str, Any]) -> Dict[str, Any]:
        """Optimize schema for better AI understanding.

        Args:
            schema: Schema to optimize

        Returns:
            Optimized schema
        """
        optimized = schema.copy()

        # Enhance descriptions
        properties = optimized.get("properties", {})
        for prop_name, prop_schema in properties.items():
            if isinstance(prop_schema, dict):
                # Make descriptions more AI-friendly
                description = prop_schema.get("description", "")

                # Add type information to description
                prop_type = prop_schema.get("type", "string")
                if prop_type not in description.lower():
                    description = f"{description} ({prop_type})"

                # Add constraints to description
                if "minimum" in prop_schema:
                    description += f" [minimum: {prop_schema['minimum']}]"
                if "maximum" in prop_schema:
                    description += f" [maximum: {prop_schema['maximum']}]"
                if "enum" in prop_schema:
                    description += f" [options: {', '.join(map(str, prop_schema['enum']))}]"

                prop_schema["description"] = description.strip()

        return optimized