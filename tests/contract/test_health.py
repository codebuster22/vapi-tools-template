"""Contract tests for the health check endpoint."""

import pytest
from datetime import datetime
from fastapi.testclient import TestClient

from src.main import app


class TestHealthContract:
    """Test the GET /health endpoint contract."""

    def test_health_check_success(self):
        """Test successful health check response."""
        client = TestClient(app)

        response = client.get("/health")

        # Contract requirements
        assert response.status_code == 200
        assert response.headers["content-type"] == "application/json"

        data = response.json()
        assert "status" in data
        assert "timestamp" in data
        assert data["status"] == "healthy"

        # Validate timestamp format (ISO 8601)
        timestamp = data["timestamp"]
        assert isinstance(timestamp, str)

        # Should be able to parse as ISO datetime
        try:
            parsed_time = datetime.fromisoformat(timestamp.replace('Z', '+00:00'))
            assert parsed_time is not None
        except ValueError:
            pytest.fail(f"Invalid timestamp format: {timestamp}")

    def test_health_check_response_structure(self):
        """Test that health response has correct structure."""
        client = TestClient(app)

        response = client.get("/health")

        assert response.status_code == 200
        data = response.json()

        # Required fields
        required_fields = ["status", "timestamp"]
        for field in required_fields:
            assert field in data, f"Missing required field: {field}"

        # Status should be string
        assert isinstance(data["status"], str)
        assert data["status"] == "healthy"

        # Timestamp should be string
        assert isinstance(data["timestamp"], str)

    def test_health_check_no_query_params(self):
        """Test health check works without query parameters."""
        client = TestClient(app)

        response = client.get("/health?param=value")

        # Should work regardless of query params
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "healthy"

    def test_health_check_method_restriction(self):
        """Test that health endpoint only accepts GET method."""
        client = TestClient(app)

        # Test other HTTP methods should not be allowed
        methods_to_test = ["POST", "PUT", "PATCH", "DELETE"]

        for method in methods_to_test:
            response = client.request(method, "/health")
            assert response.status_code == 405  # Method Not Allowed

    def test_health_check_content_type(self):
        """Test that health response has correct content type."""
        client = TestClient(app)

        response = client.get("/health")

        assert "application/json" in response.headers.get("content-type", "")

    def test_health_check_response_time(self):
        """Test that health check responds quickly."""
        import time
        client = TestClient(app)

        start_time = time.time()
        response = client.get("/health")
        end_time = time.time()

        response_time = end_time - start_time

        # Health check should be very fast (< 100ms)
        assert response_time < 0.1, f"Health check too slow: {response_time}s"
        assert response.status_code == 200

    def test_health_check_multiple_requests(self):
        """Test that health check handles multiple concurrent requests."""
        client = TestClient(app)

        # Make multiple requests
        responses = []
        for _ in range(5):
            response = client.get("/health")
            responses.append(response)

        # All should succeed
        for response in responses:
            assert response.status_code == 200
            data = response.json()
            assert data["status"] == "healthy"

    def test_health_check_timestamp_freshness(self):
        """Test that health check timestamp is current."""
        import time
        client = TestClient(app)

        before_request = datetime.utcnow()
        time.sleep(0.01)  # Small delay to ensure timestamp ordering

        response = client.get("/health")

        time.sleep(0.01)
        after_request = datetime.utcnow()

        assert response.status_code == 200
        data = response.json()

        # Parse the timestamp (remove 'Z' to get naive datetime like the endpoint)
        timestamp_str = data["timestamp"].replace('Z', '')
        response_timestamp = datetime.fromisoformat(timestamp_str)

        # All datetimes are now naive UTC, so we can compare directly
        # Allow for some clock skew (up to 1 second)
        time_diff_before = abs((response_timestamp - before_request).total_seconds())
        time_diff_after = abs((response_timestamp - after_request).total_seconds())

        assert time_diff_before < 1.0 or time_diff_after < 1.0, \
            f"Timestamp not fresh: {response_timestamp}, expected between {before_request} and {after_request}"