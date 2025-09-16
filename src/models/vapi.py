"""Pydantic models for Vapi webhook requests and responses."""

from typing import Dict, List, Any, Optional
from pydantic import BaseModel, Field, validator


class FunctionCall(BaseModel):
    """Represents the function details within a tool call."""

    name: str = Field(..., min_length=1, description="Name of the function to execute")
    arguments: Dict[str, Any] = Field(default_factory=dict, description="Parameters to pass to the function")

    @validator('name')
    def name_must_not_be_empty(cls, v):
        if not v or not v.strip():
            raise ValueError('Function name cannot be empty')
        return v


class ToolCall(BaseModel):
    """Represents an individual function call from Vapi."""

    id: str = Field(..., min_length=1, description="Unique identifier for the tool call")
    type: str = Field(default="function", description="Type of the tool call")
    function: FunctionCall = Field(..., description="Function details")

    @validator('id')
    def id_must_not_be_empty(cls, v):
        if not v or not v.strip():
            raise ValueError('Tool call ID cannot be empty')
        return v


class VapiMessage(BaseModel):
    """Container for Vapi's message structure."""

    type: str = Field(default="tool-calls", description="Message type")
    toolCallList: List[ToolCall] = Field(..., min_items=1, alias="toolCallList", description="List of tool calls to execute")

    @validator('toolCallList')
    def tool_call_list_must_not_be_empty(cls, v):
        if not v:
            raise ValueError('Tool call list cannot be empty')
        return v


class VapiWebhookRequest(BaseModel):
    """Top-level request structure from Vapi."""

    message: VapiMessage = Field(..., description="The message containing tool calls")


class ToolResult(BaseModel):
    """Result of executing a single function call."""

    toolCallId: str = Field(..., description="ID matching the original ToolCall")
    result: Optional[str] = Field(None, description="Success result as string")
    error: Optional[str] = Field(None, description="Error message if execution failed")

    @validator('result')
    def result_must_be_single_line(cls, v):
        if v is not None and ('\n' in v or '\r' in v):
            raise ValueError('Result must be a single-line string')
        return v

    @validator('error')
    def error_must_be_single_line(cls, v):
        if v is not None and ('\n' in v or '\r' in v):
            raise ValueError('Error must be a single-line string')
        return v

    @validator('error')
    def exactly_one_of_result_or_error(cls, v, values):
        result = values.get('result')

        # Both None is not allowed
        if v is None and result is None:
            raise ValueError('Either result or error must be provided')

        # Both set is not allowed
        if v is not None and result is not None:
            raise ValueError('Cannot have both result and error set')

        return v


class VapiWebhookResponse(BaseModel):
    """Response structure sent back to Vapi."""

    results: List[ToolResult] = Field(..., min_items=1, description="List of function execution results")

    @validator('results')
    def results_must_not_be_empty(cls, v):
        if not v:
            raise ValueError('Results list cannot be empty')
        return v