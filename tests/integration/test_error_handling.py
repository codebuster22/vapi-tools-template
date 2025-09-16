"""Integration tests for error handling scenarios."""

import pytest
from fastapi.testclient import TestClient

from src.main import app


class TestErrorHandlingIntegration:
    """Test error handling scenarios end-to-end."""

    def test_function_not_found_error(self):
        """Test handling of function not found errors."""
        client = TestClient(app)

        request_data = {
            "message": {
                "type": "tool-calls",
                "toolCallList": [
                    {
                        "id": "error_test_001",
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

        # Always returns 200 per Vapi requirements
        assert response.status_code == 200
        data = response.json()

        result = data["results"][0]
        assert result["toolCallId"] == "error_test_001"
        assert "error" in result
        assert result["error"] is not None
        assert "not found" in result["error"].lower() or "unknown" in result["error"].lower()
        assert "result" not in result or result["result"] is None

    def test_mixed_success_and_error_calls(self):
        """Test handling mixed successful and error calls in same request."""
        client = TestClient(app)

        request_data = {
            "message": {
                "type": "tool-calls",
                "toolCallList": [
                    {
                        "id": "mixed_success",
                        "type": "function",
                        "function": {
                            "name": "sync_dummy_function",
                            "arguments": {}
                        }
                    },
                    {
                        "id": "mixed_error",
                        "type": "function",
                        "function": {
                            "name": "bad_function_name",
                            "arguments": {}
                        }
                    },
                    {
                        "id": "mixed_success_2",
                        "type": "function",
                        "function": {
                            "name": "async_dummy_function_1",
                            "arguments": {}
                        }
                    }
                ]
            }
        }

        response = client.post("/webhook/vapi", json=request_data)

        assert response.status_code == 200
        data = response.json()

        assert len(data["results"]) == 3

        # First call should succeed
        result1 = data["results"][0]
        assert result1["toolCallId"] == "mixed_success"
        assert "result" in result1
        assert result1["result"] == "Request received, called function: sync_dummy_function"

        # Second call should error
        result2 = data["results"][1]
        assert result2["toolCallId"] == "mixed_error"
        assert "error" in result2
        assert result2["error"] is not None

        # Third call should succeed
        result3 = data["results"][2]
        assert result3["toolCallId"] == "mixed_success_2"
        assert "result" in result3
        assert result3["result"] == "Request received, called function: async_dummy_function_1"

    def test_malformed_json_handling(self):
        """Test handling of malformed JSON requests."""
        client = TestClient(app)

        # Send malformed JSON
        response = client.post(
            "/webhook/vapi",
            data='{"message": {"toolCallList": [{"id": "test", "name": }',  # Invalid JSON
            headers={"Content-Type": "application/json"}
        )

        # Should return 422 for malformed JSON
        assert response.status_code == 422

    def test_missing_required_fields(self):
        """Test handling of requests with missing required fields."""
        client = TestClient(app)

        test_cases = [
            # Missing message
            {},
            # Missing toolCallList
            {"message": {}},
            # Empty toolCallList
            {"message": {"toolCallList": []}},
            # Missing id in tool call
            {"message": {"toolCallList": [{"type": "function", "function": {"name": "test_function"}}]}},
            # Missing function in tool call
            {"message": {"toolCallList": [{"id": "test_id", "type": "function"}]}},
            # Missing name in function
            {"message": {"toolCallList": [{"id": "test_id", "type": "function", "function": {}}]}},
        ]

        for i, request_data in enumerate(test_cases):
            response = client.post("/webhook/vapi", json=request_data)

            # Should return validation error
            assert response.status_code == 422

    def test_invalid_data_types(self):
        """Test handling of invalid data types in requests."""
        client = TestClient(app)

        test_cases = [
            # id should be string, not number
            {
                "message": {
                    "toolCallList": [
                        {"id": 123, "type": "function", "function": {"name": "test_function"}}
                    ]
                }
            },
            # name should be string, not number
            {
                "message": {
                    "toolCallList": [
                        {"id": "test", "type": "function", "function": {"name": 123}}
                    ]
                }
            },
            # toolCallList should be array, not object
            {
                "message": {
                    "toolCallList": {"id": "test", "type": "function", "function": {"name": "test_function"}}
                }
            },
        ]

        for request_data in test_cases:
            response = client.post("/webhook/vapi", json=request_data)

            # Should return validation error
            assert response.status_code == 422

    def test_empty_string_values(self):
        """Test handling of empty string values."""
        client = TestClient(app)

        request_data = {
            "message": {
                "type": "tool-calls",
                "toolCallList": [
                    {
                        "id": "",  # Empty ID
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

        # Should return validation error for empty required string
        assert response.status_code == 422

        # Test empty function name
        request_data["message"]["toolCallList"][0]["id"] = "test_id"
        request_data["message"]["toolCallList"][0]["function"]["name"] = ""

        response = client.post("/webhook/vapi", json=request_data)
        assert response.status_code == 422

    def test_null_values_handling(self):
        """Test handling of null values in requests."""
        client = TestClient(app)

        test_cases = [
            # Null id
            {
                "message": {
                    "toolCallList": [
                        {"id": None, "type": "function", "function": {"name": "test_function"}}
                    ]
                }
            },
            # Null name
            {
                "message": {
                    "toolCallList": [
                        {"id": "test", "type": "function", "function": {"name": None}}
                    ]
                }
            },
        ]

        for request_data in test_cases:
            response = client.post("/webhook/vapi", json=request_data)
            assert response.status_code == 422

    def test_large_payload_handling(self):
        """Test handling of large payloads."""
        client = TestClient(app)

        # Create a large arguments object
        large_args = {f"key_{i}": f"value_{i}" * 100 for i in range(100)}

        request_data = {
            "message": {
                "type": "tool-calls",
                "toolCallList": [
                    {
                        "id": "large_payload_test",
                        "type": "function",
                        "function": {
                            "name": "sync_dummy_function",
                            "arguments": large_args
                        }
                    }
                ]
            }
        }

        response = client.post("/webhook/vapi", json=request_data)

        # Should handle large payloads successfully
        assert response.status_code == 200
        data = response.json()

        result = data["results"][0]
        assert result["toolCallId"] == "large_payload_test"
        assert result["result"] == "Request received, called function: sync_dummy_function"

    def test_special_characters_in_ids(self):
        """Test handling of special characters in tool call IDs."""
        client = TestClient(app)

        special_ids = [
            "id-with-dashes",
            "id_with_underscores",
            "id.with.dots",
            "id with spaces",
            "id@with#special$chars",
            "unicode_測試_🚀",
        ]

        for special_id in special_ids:
            request_data = {
                "message": {
                    "type": "tool-calls",
                    "toolCallList": [
                        {
                            "id": special_id,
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

            # ID should be preserved exactly
            result = data["results"][0]
            assert result["toolCallId"] == special_id
            assert result["result"] == "Request received, called function: sync_dummy_function"

    def test_error_response_format(self):
        """Test that error responses follow correct format."""
        client = TestClient(app)

        request_data = {
            "message": {
                "type": "tool-calls",
                "toolCallList": [
                    {
                        "id": "format_error_test",
                        "type": "function",
                        "function": {
                            "name": "invalid_function",
                            "arguments": {}
                        }
                    }
                ]
            }
        }

        response = client.post("/webhook/vapi", json=request_data)

        assert response.status_code == 200
        data = response.json()

        # Check response structure
        assert "results" in data
        assert len(data["results"]) == 1

        result = data["results"][0]

        # Required fields
        assert "toolCallId" in result
        assert result["toolCallId"] == "format_error_test"

        # Error case should have error field, not result field
        assert "error" in result
        assert result["error"] is not None
        assert isinstance(result["error"], str)

        # Should not have result field when there's an error
        assert "result" not in result or result["result"] is None

        # Error message should be single line
        assert "\n" not in result["error"]
        assert "\r" not in result["error"]

    def test_server_exception_handling(self):
        """Test that server handles unexpected exceptions gracefully."""
        client = TestClient(app)

        # This test would be more meaningful with actual exception scenarios
        # For now, test that the server doesn't crash on edge cases

        request_data = {
            "message": {
                "type": "tool-calls",
                "toolCallList": [
                    {
                        "id": "exception_test",
                        "type": "function",
                        "function": {
                            "name": "sync_dummy_function",
                            "arguments": {"extreme_nesting": {"level": {"deep": {"very": {"nested": "value"}}}}}
                        }
                    }
                ]
            }
        }

        response = client.post("/webhook/vapi", json=request_data)

        # Should not crash the server
        assert response.status_code == 200
        data = response.json()

        result = data["results"][0]
        assert result["toolCallId"] == "exception_test"
        # Should either succeed or fail gracefully
        assert "result" in result or "error" in result