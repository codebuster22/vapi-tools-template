"""Contract tests for the Vapi webhook endpoint."""

import pytest
from httpx import AsyncClient
from fastapi.testclient import TestClient
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from src.main import app
from src.api import webhook, health


class TestVapiWebhookContract:
    """Test the POST /webhook/vapi endpoint contract."""

    def test_sync_function_call_success(self):
        """Test successful sync function call with proper response format."""
        client = TestClient(app)

        request_data = {
            "message": {
                "type": "tool-calls",
                "toolCallList": [
                    {
                        "id": "call_123",
                        "type": "function",
                        "function": {
                            "name": "sync_dummy_function",
                            "arguments": {}
                        }
                    }
                ]
            }
        }

        response = client.post("/webhook/vapi", json=request_data)

        # Contract requirements
        assert response.status_code == 200
        assert response.headers["content-type"] == "application/json"

        data = response.json()
        assert "results" in data
        assert len(data["results"]) == 1

        result = data["results"][0]
        assert "toolCallId" in result
        assert "result" in result
        assert result["toolCallId"] == "call_123"
        assert result["result"] == "Request received, called function: sync_dummy_function"
        assert "error" not in result or result["error"] is None

    def test_async_function_call_success(self):
        """Test successful async function call with proper response format."""
        client = TestClient(app)

        request_data = {
            "message": {
                "type": "tool-calls",
                "toolCallList": [
                    {
                        "id": "call_456",
                        "type": "function",
                        "function": {
                            "name": "async_dummy_function_1",
                            "arguments": {"param": "test"}
                        }
                    }
                ]
            }
        }

        response = client.post("/webhook/vapi", json=request_data)

        # Contract requirements
        assert response.status_code == 200
        assert response.headers["content-type"] == "application/json"

        data = response.json()
        assert "results" in data
        assert len(data["results"]) == 1

        result = data["results"][0]
        assert result["toolCallId"] == "call_456"
        assert result["result"] == "Request received, called function: async_dummy_function_1"
        assert "error" not in result or result["error"] is None

    def test_multiple_function_calls(self):
        """Test multiple function calls in single request."""
        client = TestClient(app)

        request_data = {
            "message": {
                "type": "tool-calls",
                "toolCallList": [
                    {
                        "id": "call_1",
                        "type": "function",
                        "function": {
                            "name": "sync_dummy_function",
                            "arguments": {}
                        }
                    },
                    {
                        "id": "call_2",
                        "type": "function",
                        "function": {
                            "name": "async_dummy_function_2",
                            "arguments": {}
                        }
                    }
                ]
            }
        }

        response = client.post("/webhook/vapi", json=request_data)

        # Contract requirements
        assert response.status_code == 200
        data = response.json()
        assert len(data["results"]) == 2

        # Results should match the order of calls
        assert data["results"][0]["toolCallId"] == "call_1"
        assert data["results"][1]["toolCallId"] == "call_2"
        assert "sync_dummy_function" in data["results"][0]["result"]
        assert "async_dummy_function_2" in data["results"][1]["result"]

    def test_invalid_function_name_error(self):
        """Test error handling for invalid function names."""
        client = TestClient(app)

        request_data = {
            "message": {
                "type": "tool-calls",
                "toolCallList": [
                    {
                        "id": "call_error",
                        "type": "function",
                        "function": {
                            "name": "nonexistent_function",
                            "arguments": {}
                        }
                    }
                ]
            }
        }

        response = client.post("/webhook/vapi", json=request_data)

        # Contract requirements - always HTTP 200, error in body
        assert response.status_code == 200
        data = response.json()
        assert len(data["results"]) == 1

        result = data["results"][0]
        assert result["toolCallId"] == "call_error"
        assert "error" in result
        assert result["error"] is not None
        assert "not found" in result["error"].lower()
        assert "result" not in result or result["result"] is None

    def test_malformed_request_validation(self):
        """Test validation of malformed requests."""
        client = TestClient(app)

        # Missing required fields
        malformed_requests = [
            {},  # Empty body
            {"message": {}},  # Missing toolCallList
            {"message": {"toolCallList": []}},  # Empty toolCallList
            {"message": {"toolCallList": [{"id": "test"}]}},  # Missing function
            {"message": {"toolCallList": [{"function": {"name": "test"}}]}},  # Missing id
        ]

        for request_data in malformed_requests:
            response = client.post("/webhook/vapi", json=request_data)

            # Should return validation error (422) or handle gracefully
            assert response.status_code in [200, 422]

            if response.status_code == 200:
                # If handled gracefully, should have error in results
                data = response.json()
                if "results" in data and data["results"]:
                    assert "error" in data["results"][0]

    def test_request_content_type_validation(self):
        """Test that endpoint only accepts JSON content."""
        # Create a minimal app without logging middleware for this test
        test_app = FastAPI()
        test_app.include_router(webhook.router)
        test_app.add_middleware(CORSMiddleware, allow_origins=["*"])

        client = TestClient(test_app)

        # Test non-JSON content type using content parameter
        response = client.post(
            "/webhook/vapi",
            content="not json",
            headers={"Content-Type": "text/plain"}
        )

        # Should reject non-JSON content
        assert response.status_code in [400, 415, 422]

    def test_response_content_type(self):
        """Test that response is always JSON."""
        client = TestClient(app)

        request_data = {
            "message": {
                "type": "tool-calls",
                "toolCallList": [
                    {
                        "id": "test_content_type",
                        "type": "function",
                        "function": {
                            "name": "sync_dummy_function",
                            "arguments": {}
                        }
                    }
                ]
            }
        }

        response = client.post("/webhook/vapi", json=request_data)

        assert "application/json" in response.headers.get("content-type", "")

    def test_tool_call_id_preservation(self):
        """Test that tool call IDs are preserved in responses."""
        client = TestClient(app)

        unique_ids = ["unique_id_1", "special-chars_123", "call_with.dots"]

        for test_id in unique_ids:
            request_data = {
                "message": {
                    "type": "tool-calls",
                    "toolCallList": [
                        {
                            "id": test_id,
                            "type": "function",
                            "function": {
                                "name": "sync_dummy_function",
                                "arguments": {}
                            }
                        }
                    ]
                }
            }

            response = client.post("/webhook/vapi", json=request_data)

            assert response.status_code == 200
            data = response.json()
            assert data["results"][0]["toolCallId"] == test_id