"""Performance validation tests for response time requirements."""

import time
import pytest
import statistics
from fastapi.testclient import TestClient

from src.main import app


class TestResponseTimePerformance:
    """Test response time performance requirements."""

    def test_health_endpoint_response_time(self):
        """Test that health endpoint responds in under 100ms."""
        client = TestClient(app)

        # Warm up
        client.get("/health")

        # Measure response times
        response_times = []
        for _ in range(10):
            start_time = time.time()
            response = client.get("/health")
            end_time = time.time()

            response_time = (end_time - start_time) * 1000  # Convert to ms
            response_times.append(response_time)

            assert response.status_code == 200

        # Check requirements
        avg_response_time = statistics.mean(response_times)
        max_response_time = max(response_times)

        assert avg_response_time < 100, f"Average response time too slow: {avg_response_time:.2f}ms"
        assert max_response_time < 200, f"Max response time too slow: {max_response_time:.2f}ms"

    def test_sync_function_response_time(self):
        """Test that sync function calls respond in under 1 second."""
        client = TestClient(app)

        request_data = {
            "message": {
                "type": "tool-calls",
                "toolCallList": [
                    {
                        "id": "perf_test_sync",
                        "type": "function",
                        "function": {
                            "name": "sync_dummy_function",
                            "arguments": {}
                        }
                    }
                ]
            }
        }

        # Warm up
        client.post("/webhook/vapi", json=request_data)

        # Measure response times
        response_times = []
        for i in range(10):
            request_data["message"]["toolCallList"][0]["id"] = f"perf_test_sync_{i}"

            start_time = time.time()
            response = client.post("/webhook/vapi", json=request_data)
            end_time = time.time()

            response_time = (end_time - start_time) * 1000  # Convert to ms
            response_times.append(response_time)

            assert response.status_code == 200

        # Check requirements (< 1 second = 1000ms)
        avg_response_time = statistics.mean(response_times)
        max_response_time = max(response_times)

        assert avg_response_time < 1000, f"Average response time too slow: {avg_response_time:.2f}ms"
        assert max_response_time < 1500, f"Max response time too slow: {max_response_time:.2f}ms"

    def test_async_function_response_time(self):
        """Test that async function calls respond in under 1 second."""
        client = TestClient(app)

        request_data = {
            "message": {
                "type": "tool-calls",
                "toolCallList": [
                    {
                        "id": "perf_test_async",
                        "type": "function",
                        "function": {
                            "name": "async_dummy_function_1",
                            "arguments": {}
                        }
                    }
                ]
            }
        }

        # Warm up
        client.post("/webhook/vapi", json=request_data)

        # Measure response times
        response_times = []
        for i in range(10):
            request_data["message"]["toolCallList"][0]["id"] = f"perf_test_async_{i}"

            start_time = time.time()
            response = client.post("/webhook/vapi", json=request_data)
            end_time = time.time()

            response_time = (end_time - start_time) * 1000  # Convert to ms
            response_times.append(response_time)

            assert response.status_code == 200

        # Check requirements (< 1 second = 1000ms)
        avg_response_time = statistics.mean(response_times)
        max_response_time = max(response_times)

        assert avg_response_time < 1000, f"Average response time too slow: {avg_response_time:.2f}ms"
        assert max_response_time < 1500, f"Max response time too slow: {max_response_time:.2f}ms"

    def test_multiple_function_calls_response_time(self):
        """Test that multiple function calls in one request respond in under 1 second."""
        client = TestClient(app)

        request_data = {
            "message": {
                "type": "tool-calls",
                "toolCallList": [
                    {
                        "id": "multi_perf_1",
                        "type": "function",
                        "function": {
                            "name": "sync_dummy_function",
                            "arguments": {}
                        }
                    },
                    {
                        "id": "multi_perf_2",
                        "type": "function",
                        "function": {
                            "name": "async_dummy_function_1",
                            "arguments": {}
                        }
                    },
                    {
                        "id": "multi_perf_3",
                        "type": "function",
                        "function": {
                            "name": "async_dummy_function_2",
                            "arguments": {}
                        }
                    }
                ]
            }
        }

        # Warm up
        client.post("/webhook/vapi", json=request_data)

        # Measure response times
        response_times = []
        for i in range(5):  # Fewer iterations for multi-call test
            # Update IDs to avoid conflicts
            for j, tool_call in enumerate(request_data["message"]["toolCallList"]):
                tool_call["id"] = f"multi_perf_{j}_{i}"

            start_time = time.time()
            response = client.post("/webhook/vapi", json=request_data)
            end_time = time.time()

            response_time = (end_time - start_time) * 1000  # Convert to ms
            response_times.append(response_time)

            assert response.status_code == 200
            data = response.json()
            assert len(data["results"]) == 3

        # Check requirements (< 1 second = 1000ms)
        avg_response_time = statistics.mean(response_times)
        max_response_time = max(response_times)

        assert avg_response_time < 1000, f"Average response time too slow: {avg_response_time:.2f}ms"
        assert max_response_time < 1500, f"Max response time too slow: {max_response_time:.2f}ms"

    def test_concurrent_requests_performance(self):
        """Test performance under concurrent load."""
        import concurrent.futures
        client = TestClient(app)

        def make_request(request_id):
            request_data = {
                "message": {
                    "type": "tool-calls",
                    "toolCallList": [
                        {
                            "id": f"concurrent_perf_{request_id}",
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

            return (end_time - start_time) * 1000, response.status_code

        # Make 5 concurrent requests
        with concurrent.futures.ThreadPoolExecutor(max_workers=5) as executor:
            futures = [executor.submit(make_request, i) for i in range(5)]

            results = []
            for future in concurrent.futures.as_completed(futures):
                response_time, status_code = future.result()
                results.append((response_time, status_code))

        # All should succeed
        response_times = [rt for rt, _ in results]
        status_codes = [sc for _, sc in results]

        assert all(sc == 200 for sc in status_codes), "Some concurrent requests failed"

        # Performance should still be good under light concurrent load
        avg_response_time = statistics.mean(response_times)
        max_response_time = max(response_times)

        # Allow slightly higher times under concurrent load
        assert avg_response_time < 1500, f"Concurrent average response time too slow: {avg_response_time:.2f}ms"
        assert max_response_time < 2000, f"Concurrent max response time too slow: {max_response_time:.2f}ms"

    def test_large_payload_response_time(self):
        """Test response time with large payloads."""
        client = TestClient(app)

        # Create large arguments
        large_args = {f"key_{i}": f"value_{i}" * 50 for i in range(50)}

        request_data = {
            "message": {
                "type": "tool-calls",
                "toolCallList": [
                    {
                        "id": "large_payload_perf",
                        "type": "function",
                        "function": {
                            "name": "sync_dummy_function",
                            "arguments": large_args
                        }
                    }
                ]
            }
        }

        # Warm up
        client.post("/webhook/vapi", json=request_data)

        # Measure response times
        response_times = []
        for i in range(5):
            request_data["message"]["toolCallList"][0]["id"] = f"large_payload_perf_{i}"

            start_time = time.time()
            response = client.post("/webhook/vapi", json=request_data)
            end_time = time.time()

            response_time = (end_time - start_time) * 1000  # Convert to ms
            response_times.append(response_time)

            assert response.status_code == 200

        # Large payloads should still respond reasonably fast
        avg_response_time = statistics.mean(response_times)
        max_response_time = max(response_times)

        assert avg_response_time < 2000, f"Large payload average response time too slow: {avg_response_time:.2f}ms"
        assert max_response_time < 3000, f"Large payload max response time too slow: {max_response_time:.2f}ms"

    def test_response_time_statistics(self):
        """Generate response time statistics for monitoring."""
        client = TestClient(app)

        request_data = {
            "message": {
                "type": "tool-calls",
                "toolCallList": [
                    {
                        "id": "stats_test",
                        "type": "function",
                        "function": {
                            "name": "sync_dummy_function",
                            "arguments": {}
                        }
                    }
                ]
            }
        }

        # Collect statistics
        response_times = []
        for i in range(50):  # Larger sample for statistics
            request_data["message"]["toolCallList"][0]["id"] = f"stats_test_{i}"

            start_time = time.time()
            response = client.post("/webhook/vapi", json=request_data)
            end_time = time.time()

            response_time = (end_time - start_time) * 1000
            response_times.append(response_time)

            assert response.status_code == 200

        # Calculate statistics
        mean_time = statistics.mean(response_times)
        median_time = statistics.median(response_times)
        stdev_time = statistics.stdev(response_times)
        min_time = min(response_times)
        max_time = max(response_times)

        # Calculate percentiles
        sorted_times = sorted(response_times)
        p95_time = sorted_times[int(0.95 * len(sorted_times))]
        p99_time = sorted_times[int(0.99 * len(sorted_times))]

        # Print statistics for monitoring
        print(f"\nResponse Time Statistics (50 requests):")
        print(f"Mean: {mean_time:.2f}ms")
        print(f"Median: {median_time:.2f}ms")
        print(f"Std Dev: {stdev_time:.2f}ms")
        print(f"Min: {min_time:.2f}ms")
        print(f"Max: {max_time:.2f}ms")
        print(f"95th percentile: {p95_time:.2f}ms")
        print(f"99th percentile: {p99_time:.2f}ms")

        # Performance requirements
        assert mean_time < 500, f"Mean response time too slow: {mean_time:.2f}ms"
        assert p95_time < 1000, f"95th percentile too slow: {p95_time:.2f}ms"
        assert p99_time < 1500, f"99th percentile too slow: {p99_time:.2f}ms"