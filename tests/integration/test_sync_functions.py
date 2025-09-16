"""Integration tests for synchronous function execution."""

import pytest
from fastapi.testclient import TestClient

from src.main import app


class TestSyncFunctionIntegration:
    """Test synchronous function execution end-to-end."""

    def test_sync_dummy_function_execution(self):
        """Test that sync_dummy_function executes correctly."""
        client = TestClient(app)

        request_data = {
            "message": {
                "type": "tool-calls",
                "toolCallList": [
                    {
                        "id": "sync_test_001",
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

        result = data["results"][0]
        assert result["toolCallId"] == "sync_test_001"
        assert result["result"] == "Request received, called function: sync_dummy_function"
        assert "error" not in result or result["error"] is None

    def test_sync_function_with_arguments(self):
        """Test sync function execution with various arguments."""
        client = TestClient(app)

        test_arguments = [
            {},
            {"simple": "value"},
            {"number": 42},
            {"boolean": True},
            {"nested": {"key": "value"}},
            {"array": [1, 2, 3]},
            {
                "complex": {
                    "string": "test",
                    "number": 123,
                    "boolean": False,
                    "array": ["a", "b", "c"],
                    "nested": {"deep": "value"}
                }
            }
        ]

        for i, args in enumerate(test_arguments):
            request_data = {
                "message": {
                    "type": "tool-calls",
                    "toolCallList": [
                        {
                            "id": f"sync_args_test_{i}",
                            "type": "function",
                            "function": {
                                "name": "sync_dummy_function",
                                "arguments": args
                            }
                        }
                    ]
                }
            }

            response = client.post("/webhook/vapi", json=request_data)

            assert response.status_code == 200
            data = response.json()

            result = data["results"][0]
            assert result["toolCallId"] == f"sync_args_test_{i}"
            assert result["result"] == "Request received, called function: sync_dummy_function"

    def test_sync_function_response_time(self):
        """Test that sync function responds within acceptable time."""
        import time
        client = TestClient(app)

        request_data = {
            "message": {
                "type": "tool-calls",
                "toolCallList": [
                    {
                        "id": "sync_perf_test",
                        "type": "function",
                        "function": {
                            "name": "sync_dummy_function",
                            "arguments": {}
                        }
                    }
                ]
            }
        }

        start_time = time.time()
        response = client.post("/webhook/vapi", json=request_data)
        end_time = time.time()

        response_time = end_time - start_time

        # Should be well under 1 second requirement
        assert response_time < 0.5, f"Sync function too slow: {response_time}s"
        assert response.status_code == 200

        data = response.json()
        assert data["results"][0]["result"] == "Request received, called function: sync_dummy_function"

    def test_sync_function_error_handling(self):
        """Test error handling when sync function raises exception."""
        client = TestClient(app)

        # This test assumes we might have error scenarios
        # For now, we test with invalid function name
        request_data = {
            "message": {
                "type": "tool-calls",
                "toolCallList": [
                    {
                        "id": "sync_error_test",
                        "type": "function",
                        "function": {
                            "name": "sync_nonexistent_function",
                            "arguments": {}
                        }
                    }
                ]
            }
        }

        response = client.post("/webhook/vapi", json=request_data)

        # Should still return 200 with error in body
        assert response.status_code == 200
        data = response.json()

        result = data["results"][0]
        assert result["toolCallId"] == "sync_error_test"
        assert "error" in result
        assert result["error"] is not None
        assert "result" not in result or result["result"] is None

    def test_multiple_sync_functions_sequential(self):
        """Test multiple sync function calls in sequence."""
        client = TestClient(app)

        # Make multiple sequential requests
        call_ids = ["seq_1", "seq_2", "seq_3"]
        results = []

        for call_id in call_ids:
            request_data = {
                "message": {
                    "type": "tool-calls",
                    "toolCallList": [
                        {
                            "id": call_id,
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
            results.append(data["results"][0])

        # All should succeed
        for i, result in enumerate(results):
            assert result["toolCallId"] == call_ids[i]
            assert result["result"] == "Request received, called function: sync_dummy_function"

    def test_sync_function_concurrent_calls(self):
        """Test sync function handling concurrent requests."""
        import concurrent.futures
        import threading
        client = TestClient(app)

        def make_request(call_id):
            request_data = {
                "message": {
                    "type": "tool-calls",
                    "toolCallList": [
                        {
                            "id": call_id,
                            "type": "function",
                            "function": {
                                "name": "sync_dummy_function",
                                "arguments": {}
                            }
                        }
                    ]
                }
            }
            return client.post("/webhook/vapi", json=request_data)

        # Make 5 concurrent requests
        call_ids = [f"concurrent_{i}" for i in range(5)]

        with concurrent.futures.ThreadPoolExecutor(max_workers=5) as executor:
            futures = [executor.submit(make_request, call_id) for call_id in call_ids]

            responses = []
            for future in concurrent.futures.as_completed(futures):
                response = future.result()
                responses.append(response)

        # All should succeed
        assert len(responses) == 5
        for response in responses:
            assert response.status_code == 200
            data = response.json()
            assert "sync_dummy_function" in data["results"][0]["result"]

    def test_sync_function_return_value_format(self):
        """Test that sync function returns value in correct format."""
        client = TestClient(app)

        request_data = {
            "message": {
                "type": "tool-calls",
                "toolCallList": [
                    {
                        "id": "format_test",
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

        result = data["results"][0]

        # Check format matches requirement: "Request received, called function: FUNCTION_NAME"
        expected_format = "Request received, called function: sync_dummy_function"
        assert result["result"] == expected_format

        # Result should be a single-line string
        assert isinstance(result["result"], str)
        assert "\n" not in result["result"]
        assert "\r" not in result["result"]