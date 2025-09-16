"""Integration tests for asynchronous function execution."""

import pytest
import asyncio
from fastapi.testclient import TestClient

from src.main import app


class TestAsyncFunctionIntegration:
    """Test asynchronous function execution end-to-end."""

    def test_async_dummy_function_1_execution(self):
        """Test that async_dummy_function_1 executes correctly."""
        client = TestClient(app)

        request_data = {
            "message": {
                "type": "tool-calls",
                "toolCallList": [
                    {
                        "id": "async1_test_001",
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

        result = data["results"][0]
        assert result["toolCallId"] == "async1_test_001"
        assert result["result"] == "Request received, called function: async_dummy_function_1"
        assert "error" not in result or result["error"] is None

    def test_async_dummy_function_2_execution(self):
        """Test that async_dummy_function_2 executes correctly."""
        client = TestClient(app)

        request_data = {
            "message": {
                "type": "tool-calls",
                "toolCallList": [
                    {
                        "id": "async2_test_001",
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

        assert response.status_code == 200
        data = response.json()

        result = data["results"][0]
        assert result["toolCallId"] == "async2_test_001"
        assert result["result"] == "Request received, called function: async_dummy_function_2"
        assert "error" not in result or result["error"] is None

    def test_async_functions_with_arguments(self):
        """Test async function execution with various arguments."""
        client = TestClient(app)

        test_cases = [
            ("async_dummy_function_1", {}),
            ("async_dummy_function_1", {"param": "test"}),
            ("async_dummy_function_2", {"complex": {"nested": "value"}}),
            ("async_dummy_function_2", {"array": [1, 2, 3]}),
        ]

        for i, (function_name, args) in enumerate(test_cases):
            request_data = {
                "message": {
                    "type": "tool-calls",
                    "toolCallList": [
                        {
                            "id": f"async_args_test_{i}",
                            "type": "function",
                            "function": {
                                "name": function_name,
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
            assert result["toolCallId"] == f"async_args_test_{i}"
            assert result["result"] == f"Request received, called function: {function_name}"

    def test_mixed_async_sync_calls(self):
        """Test calling both async and sync functions in same request."""
        client = TestClient(app)

        request_data = {
            "message": {
                "type": "tool-calls",
                "toolCallList": [
                    {
                        "id": "mixed_1",
                        "type": "function",
                        "function": {
                            "name": "sync_dummy_function",
                            "arguments": {}
                        }
                    },
                    {
                        "id": "mixed_2",
                        "type": "function",
                        "function": {
                            "name": "async_dummy_function_1",
                            "arguments": {}
                        }
                    },
                    {
                        "id": "mixed_3",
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

        assert response.status_code == 200
        data = response.json()

        assert len(data["results"]) == 3

        # Check each result
        expected_results = [
            ("mixed_1", "sync_dummy_function"),
            ("mixed_2", "async_dummy_function_1"),
            ("mixed_3", "async_dummy_function_2"),
        ]

        for i, (expected_id, expected_function) in enumerate(expected_results):
            result = data["results"][i]
            assert result["toolCallId"] == expected_id
            assert result["result"] == f"Request received, called function: {expected_function}"

    def test_async_function_response_time(self):
        """Test that async functions respond within acceptable time."""
        import time
        client = TestClient(app)

        request_data = {
            "message": {
                "type": "tool-calls",
                "toolCallList": [
                    {
                        "id": "async_perf_test",
                        "type": "function",
                        "function": {
                            "name": "async_dummy_function_1",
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
        assert response_time < 0.5, f"Async function too slow: {response_time}s"
        assert response.status_code == 200

        data = response.json()
        assert data["results"][0]["result"] == "Request received, called function: async_dummy_function_1"

    def test_multiple_async_functions_same_request(self):
        """Test multiple async function calls in same request."""
        client = TestClient(app)

        request_data = {
            "message": {
                "type": "tool-calls",
                "toolCallList": [
                    {
                        "id": "multi_async_1",
                        "type": "function",
                        "function": {
                            "name": "async_dummy_function_1",
                            "arguments": {"param1": "value1"}
                        }
                    },
                    {
                        "id": "multi_async_2",
                        "type": "function",
                        "function": {
                            "name": "async_dummy_function_2",
                            "arguments": {"param2": "value2"}
                        }
                    },
                    {
                        "id": "multi_async_3",
                        "type": "function",
                        "function": {
                            "name": "async_dummy_function_1",
                            "arguments": {"param3": "value3"}
                        }
                    }
                ]
            }
        }

        response = client.post("/webhook/vapi", json=request_data)

        assert response.status_code == 200
        data = response.json()

        assert len(data["results"]) == 3

        # Check results are in correct order
        expected_pairs = [
            ("multi_async_1", "async_dummy_function_1"),
            ("multi_async_2", "async_dummy_function_2"),
            ("multi_async_3", "async_dummy_function_1"),
        ]

        for i, (expected_id, expected_function) in enumerate(expected_pairs):
            result = data["results"][i]
            assert result["toolCallId"] == expected_id
            assert result["result"] == f"Request received, called function: {expected_function}"

    def test_async_function_error_handling(self):
        """Test error handling when async function encounters issues."""
        client = TestClient(app)

        # Test with non-existent async function
        request_data = {
            "message": {
                "type": "tool-calls",
                "toolCallList": [
                    {
                        "id": "async_error_test",
                        "type": "function",
                        "function": {
                            "name": "async_nonexistent_function",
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
        assert result["toolCallId"] == "async_error_test"
        assert "error" in result
        assert result["error"] is not None
        assert "result" not in result or result["result"] is None

    def test_async_function_concurrent_requests(self):
        """Test async function handling under concurrent load."""
        import concurrent.futures
        client = TestClient(app)

        def make_async_request(call_id, function_name):
            request_data = {
                "message": {
                    "type": "tool-calls",
                    "toolCallList": [
                        {
                            "id": call_id,
                            "type": "function",
                            "function": {
                                "name": function_name,
                                "arguments": {}
                            }
                        }
                    ]
                }
            }
            return client.post("/webhook/vapi", json=request_data)

        # Make 6 concurrent requests (3 for each async function)
        requests = [
            ("concurrent_async1_1", "async_dummy_function_1"),
            ("concurrent_async1_2", "async_dummy_function_1"),
            ("concurrent_async1_3", "async_dummy_function_1"),
            ("concurrent_async2_1", "async_dummy_function_2"),
            ("concurrent_async2_2", "async_dummy_function_2"),
            ("concurrent_async2_3", "async_dummy_function_2"),
        ]

        with concurrent.futures.ThreadPoolExecutor(max_workers=6) as executor:
            futures = [
                executor.submit(make_async_request, call_id, func_name)
                for call_id, func_name in requests
            ]

            responses = []
            for future in concurrent.futures.as_completed(futures):
                response = future.result()
                responses.append(response)

        # All should succeed
        assert len(responses) == 6
        for response in responses:
            assert response.status_code == 200
            data = response.json()
            result = data["results"][0]
            assert "async_dummy_function" in result["result"]

    def test_async_function_return_format(self):
        """Test that async functions return value in correct format."""
        client = TestClient(app)

        functions_to_test = ["async_dummy_function_1", "async_dummy_function_2"]

        for function_name in functions_to_test:
            request_data = {
                "message": {
                    "type": "tool-calls",
                    "toolCallList": [
                        {
                            "id": f"format_test_{function_name}",
                            "type": "function",
                            "function": {
                                "name": function_name,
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

            # Check format matches requirement
            expected_format = f"Request received, called function: {function_name}"
            assert result["result"] == expected_format

            # Result should be a single-line string
            assert isinstance(result["result"], str)
            assert "\n" not in result["result"]
            assert "\r" not in result["result"]