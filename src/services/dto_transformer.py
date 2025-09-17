"""CreateFunctionToolDto transformer for Vapi tool registration.

This service transforms VapiFunctionMetadata objects into CreateFunctionToolDto
objects that are compatible with the Vapi platform API.
"""

from typing import List, Dict, Any, Optional
from vapi import CreateFunctionToolDto
from vapi.types.open_ai_function import OpenAiFunction
from vapi.types.server import Server
import logging

from ..models.metadata import VapiFunctionMetadata
from ..models.tools import GeneratedTool

logger = logging.getLogger(__name__)


class DtoTransformerService:
    """Service for transforming function metadata into Vapi DTOs."""

    def __init__(self, server_base_url: Optional[str] = None):
        """Initialize the DTO transformer service.

        Args:
            server_base_url: Default base URL for webhook endpoints
        """
        self.server_base_url = server_base_url

    def transform_to_dto(
        self,
        metadata: VapiFunctionMetadata,
        server_base_url: Optional[str] = None
    ) -> CreateFunctionToolDto:
        """Transform VapiFunctionMetadata to CreateFunctionToolDto.

        Args:
            metadata: Function metadata to transform
            server_base_url: Base URL for webhook (overrides default)

        Returns:
            CreateFunctionToolDto ready for registration

        Raises:
            ValueError: If required data is missing or invalid
        """
        # Determine server URL
        webhook_base_url = server_base_url or metadata.server_url or self.server_base_url

        if not webhook_base_url:
            raise ValueError(
                f"No server URL provided for function '{metadata.name}'. "
                "Provide server_base_url parameter, set metadata.server_url, "
                "or initialize transformer with default server_base_url."
            )

        # Create OpenAI function specification
        openai_function = self._create_openai_function(metadata)

        # Create server specification
        server = self._create_server_spec(metadata, webhook_base_url)

        # Create and return DTO
        dto = CreateFunctionToolDto(
            function=openai_function,
            server=server
        )

        logger.debug(f"Transformed {metadata.name} to CreateFunctionToolDto")
        return dto

    def transform_multiple(
        self,
        metadata_list: List[VapiFunctionMetadata],
        server_base_url: Optional[str] = None
    ) -> List[CreateFunctionToolDto]:
        """Transform multiple metadata objects to DTOs.

        Args:
            metadata_list: List of function metadata
            server_base_url: Base URL for webhooks

        Returns:
            List of CreateFunctionToolDto objects
        """
        dtos = []

        for metadata in metadata_list:
            try:
                dto = self.transform_to_dto(metadata, server_base_url)
                dtos.append(dto)
            except Exception as e:
                logger.error(f"Error transforming {metadata.name}: {e}")
                # Continue with other functions rather than failing completely

        logger.info(f"Successfully transformed {len(dtos)}/{len(metadata_list)} functions to DTOs")
        return dtos

    def transform_to_generated_tool(
        self,
        metadata: VapiFunctionMetadata,
        server_base_url: Optional[str] = None
    ) -> GeneratedTool:
        """Transform metadata to GeneratedTool wrapper.

        Args:
            metadata: Function metadata to transform
            server_base_url: Base URL for webhook

        Returns:
            GeneratedTool with DTO and metadata
        """
        # Get DTO
        dto = self.transform_to_dto(metadata, server_base_url)

        # Create complete webhook URL
        webhook_base_url = server_base_url or metadata.server_url or self.server_base_url
        webhook_url = f"{webhook_base_url.rstrip('/')}{metadata.endpoint_path}"

        # Create GeneratedTool
        return GeneratedTool(
            function_name=metadata.name,
            dto_object=dto,
            webhook_endpoint=webhook_url
        )

    def transform_multiple_to_generated_tools(
        self,
        metadata_list: List[VapiFunctionMetadata],
        server_base_url: Optional[str] = None
    ) -> List[GeneratedTool]:
        """Transform multiple metadata objects to GeneratedTool objects.

        Args:
            metadata_list: List of function metadata
            server_base_url: Base URL for webhooks

        Returns:
            List of GeneratedTool objects
        """
        tools = []

        for metadata in metadata_list:
            try:
                tool = self.transform_to_generated_tool(metadata, server_base_url)
                tools.append(tool)
            except Exception as e:
                logger.error(f"Error creating GeneratedTool for {metadata.name}: {e}")

        logger.info(f"Successfully created {len(tools)}/{len(metadata_list)} GeneratedTool objects")
        return tools

    def _create_openai_function(self, metadata: VapiFunctionMetadata) -> OpenAiFunction:
        """Create OpenAI function specification from metadata.

        Args:
            metadata: Function metadata

        Returns:
            OpenAiFunction object
        """
        # Validate parameters schema
        parameters = metadata.parameters
        if not parameters or not isinstance(parameters, dict):
            logger.warning(f"Function {metadata.name} has invalid parameters, using empty schema")
            parameters = {
                "type": "object",
                "properties": {},
                "required": []
            }

        # Ensure required schema structure
        if parameters.get("type") != "object":
            parameters["type"] = "object"

        if "properties" not in parameters:
            parameters["properties"] = {}

        if "required" not in parameters:
            parameters["required"] = []

        return OpenAiFunction(
            name=metadata.name,
            description=metadata.description,
            parameters=parameters
        )

    def _create_server_spec(
        self,
        metadata: VapiFunctionMetadata,
        webhook_base_url: str
    ) -> Server:
        """Create server specification for webhook endpoint.

        Args:
            metadata: Function metadata
            webhook_base_url: Base URL for webhook server

        Returns:
            Server object with webhook URL
        """
        # Build complete webhook URL
        base_url = webhook_base_url.rstrip('/')
        endpoint_path = metadata.endpoint_path
        webhook_url = f"{base_url}{endpoint_path}"

        # Validate URL format
        self._validate_webhook_url(webhook_url)

        return Server(url=webhook_url)

    def _validate_webhook_url(self, webhook_url: str) -> None:
        """Validate webhook URL format.

        Args:
            webhook_url: URL to validate

        Raises:
            ValueError: If URL is invalid
        """
        from urllib.parse import urlparse

        try:
            parsed = urlparse(webhook_url)
            if not parsed.scheme or not parsed.netloc:
                raise ValueError(f"Invalid webhook URL format: {webhook_url}")

            if parsed.scheme not in ['http', 'https']:
                raise ValueError(f"Webhook URL must use HTTP or HTTPS: {webhook_url}")

        except Exception as e:
            raise ValueError(f"Invalid webhook URL '{webhook_url}': {e}")

    def get_dto_summary(self, dto: CreateFunctionToolDto) -> Dict[str, Any]:
        """Get summary information about a DTO.

        Args:
            dto: CreateFunctionToolDto to summarize

        Returns:
            Dictionary with DTO summary
        """
        try:
            return {
                "function_name": dto.function.name,
                "description": dto.function.description,
                "webhook_url": dto.server.url,
                "parameter_count": len(dto.function.parameters.get("properties", {})),
                "required_params": len(dto.function.parameters.get("required", [])),
                "has_parameters": bool(dto.function.parameters.get("properties"))
            }
        except Exception as e:
            return {
                "error": f"Error getting DTO summary: {e}",
                "dto_type": type(dto).__name__
            }

    def validate_dto(self, dto: CreateFunctionToolDto) -> List[str]:
        """Validate CreateFunctionToolDto for completeness.

        Args:
            dto: DTO to validate

        Returns:
            List of validation errors (empty if valid)
        """
        errors = []

        try:
            # Validate function component
            if not hasattr(dto, 'function') or not dto.function:
                errors.append("DTO missing function specification")
            else:
                func = dto.function

                if not hasattr(func, 'name') or not func.name:
                    errors.append("Function missing name")

                if not hasattr(func, 'description') or not func.description:
                    errors.append("Function missing description")

                if not hasattr(func, 'parameters'):
                    errors.append("Function missing parameters")
                else:
                    # Validate parameters schema
                    params = func.parameters
                    if not isinstance(params, dict):
                        errors.append("Function parameters must be a dictionary")
                    else:
                        if params.get("type") != "object":
                            errors.append("Function parameters type must be 'object'")

                        if "properties" not in params:
                            errors.append("Function parameters must have 'properties'")

            # Validate server component
            if not hasattr(dto, 'server') or not dto.server:
                errors.append("DTO missing server specification")
            else:
                server = dto.server

                if not hasattr(server, 'url') or not server.url:
                    errors.append("Server missing URL")
                else:
                    # Validate URL format
                    try:
                        self._validate_webhook_url(server.url)
                    except ValueError as e:
                        errors.append(str(e))

        except Exception as e:
            errors.append(f"Error during DTO validation: {e}")

        return errors

    def optimize_dto_for_ai(self, dto: CreateFunctionToolDto) -> CreateFunctionToolDto:
        """Optimize DTO for better AI understanding.

        Args:
            dto: DTO to optimize

        Returns:
            Optimized DTO with enhanced descriptions
        """
        try:
            # Create new function with enhanced description
            enhanced_description = self._enhance_description(
                dto.function.description,
                dto.function.parameters
            )

            # Create new parameters with enhanced parameter descriptions
            enhanced_parameters = self._enhance_parameters(dto.function.parameters)

            # Create optimized function
            optimized_function = OpenAiFunction(
                name=dto.function.name,
                description=enhanced_description,
                parameters=enhanced_parameters
            )

            # Return optimized DTO
            return CreateFunctionToolDto(
                function=optimized_function,
                server=dto.server
            )

        except Exception as e:
            logger.warning(f"Error optimizing DTO: {e}")
            return dto  # Return original if optimization fails

    def _enhance_description(self, description: str, parameters: Dict[str, Any]) -> str:
        """Enhance function description for better AI understanding.

        Args:
            description: Original description
            parameters: Function parameters

        Returns:
            Enhanced description
        """
        enhanced = description

        # Add parameter summary
        param_count = len(parameters.get("properties", {}))
        if param_count > 0:
            enhanced += f" (Takes {param_count} parameter{'s' if param_count != 1 else ''})"

        # Add required parameter info
        required = parameters.get("required", [])
        if required:
            enhanced += f" [Required: {', '.join(required)}]"

        return enhanced

    def _enhance_parameters(self, parameters: Dict[str, Any]) -> Dict[str, Any]:
        """Enhance parameter descriptions for better AI understanding.

        Args:
            parameters: Original parameters schema

        Returns:
            Enhanced parameters schema
        """
        enhanced = parameters.copy()
        properties = enhanced.get("properties", {})

        for param_name, param_schema in properties.items():
            if isinstance(param_schema, dict):
                # Enhance description with type information
                param_type = param_schema.get("type", "string")
                description = param_schema.get("description", f"Parameter: {param_name}")

                # Add type info if not already present
                if param_type not in description.lower():
                    description = f"{description} ({param_type})"

                # Add format info if present
                if "format" in param_schema:
                    description += f" [format: {param_schema['format']}]"

                # Add enum options if present
                if "enum" in param_schema:
                    options = ', '.join(map(str, param_schema['enum']))
                    description += f" [options: {options}]"

                param_schema["description"] = description

        return enhanced