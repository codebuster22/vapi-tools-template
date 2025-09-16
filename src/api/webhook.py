"""FastAPI webhook endpoint for Vapi tool calls."""

import logging
from typing import List
from fastapi import APIRouter, HTTPException
from pydantic import ValidationError

from src.models.vapi import VapiWebhookRequest, VapiWebhookResponse, ToolResult
from src.services.functions import function_registry

logger = logging.getLogger(__name__)

router = APIRouter()


@router.post("/webhook/vapi", response_model=VapiWebhookResponse)
async def handle_vapi_webhook(request: VapiWebhookRequest) -> VapiWebhookResponse:
    """Handle Vapi webhook requests for custom tool calls.

    Args:
        request: The incoming webhook request from Vapi

    Returns:
        Response containing results for each tool call
    """
    logger.info(f"Received Vapi webhook request with {len(request.message.toolCallList)} tool calls")

    results: List[ToolResult] = []

    for tool_call in request.message.toolCallList:
        logger.info(f"Processing tool call: {tool_call.id} -> {tool_call.function.name}")

        try:
            # Execute the function
            result = await function_registry.execute_function(
                tool_call.function.name,
                tool_call.function.arguments
            )

            # Create successful result
            tool_result = ToolResult(
                toolCallId=tool_call.id,
                result=result
            )
            results.append(tool_result)

            logger.info(f"Tool call {tool_call.id} executed successfully")

        except ValueError as e:
            # Function not found error
            error_message = str(e)
            tool_result = ToolResult(
                toolCallId=tool_call.id,
                error=error_message
            )
            results.append(tool_result)

            logger.warning(f"Tool call {tool_call.id} failed: {error_message}")

        except Exception as e:
            # Unexpected error
            error_message = f"Execution error: {str(e)}"
            tool_result = ToolResult(
                toolCallId=tool_call.id,
                error=error_message
            )
            results.append(tool_result)

            logger.error(f"Tool call {tool_call.id} failed with unexpected error: {str(e)}")

    response = VapiWebhookResponse(results=results)
    logger.info(f"Returning response with {len(results)} results")

    return response