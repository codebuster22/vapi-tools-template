"""Request/response logging middleware."""

import json
import time
import logging
from typing import Callable
from fastapi import Request, Response
from starlette.middleware.base import BaseHTTPMiddleware

logger = logging.getLogger(__name__)


class LoggingMiddleware(BaseHTTPMiddleware):
    """Middleware for logging requests and responses."""

    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        """Process request and response with logging.

        Args:
            request: The incoming request
            call_next: The next middleware/endpoint

        Returns:
            The response from the endpoint
        """
        # Start timing
        start_time = time.time()

        # Log request
        await self._log_request(request)

        # Process request
        response = await call_next(request)

        # Calculate response time
        process_time = time.time() - start_time

        # Log response
        await self._log_response(request, response, process_time)

        return response

    async def _log_request(self, request: Request) -> None:
        """Log incoming request details.

        Args:
            request: The incoming request
        """
        # Create request log entry
        log_data = {
            "type": "request",
            "method": request.method,
            "url": str(request.url),
            "path": request.url.path,
            "query_params": dict(request.query_params),
            "headers": dict(request.headers),
            "client_ip": request.client.host if request.client else None,
        }

        # Log request body for webhook endpoints (but not for health checks)
        if request.url.path.startswith("/webhook"):
            try:
                # Read body (this consumes the stream, so we need to replace it)
                body = await request.body()
                if body:
                    try:
                        body_json = json.loads(body.decode('utf-8'))
                        log_data["body"] = body_json
                    except (json.JSONDecodeError, UnicodeDecodeError):
                        # Handle non-JSON body safely
                        try:
                            body_text = body.decode('utf-8', errors='replace')[:1000]
                            log_data["body_raw"] = body_text
                        except Exception:
                            log_data["body_raw"] = "<unreadable binary data>"

                # Replace the body stream for the actual endpoint
                async def receive():
                    return {"type": "http.request", "body": body}

                request._receive = receive
            except Exception as e:
                logger.warning(f"Could not read request body: {e}")

        try:
            logger.info(f"Request: {json.dumps(log_data, default=str)}")
        except (TypeError, ValueError) as e:
            # Fallback if JSON serialization fails
            logger.info(f"Request: {log_data.get('method', 'UNKNOWN')} {log_data.get('path', 'UNKNOWN')} (serialization failed: {e})")

    async def _log_response(self, request: Request, response: Response, process_time: float) -> None:
        """Log response details.

        Args:
            request: The original request
            response: The response
            process_time: Time taken to process the request
        """
        log_data = {
            "type": "response",
            "method": request.method,
            "url": str(request.url),
            "path": request.url.path,
            "status_code": response.status_code,
            "process_time_ms": round(process_time * 1000, 2),
            "response_headers": dict(response.headers),
        }

        # Add response body for webhook endpoints
        if request.url.path.startswith("/webhook") and hasattr(response, 'body'):
            try:
                if response.body:
                    body_str = response.body.decode('utf-8')
                    try:
                        body_json = json.loads(body_str)
                        log_data["response_body"] = body_json
                    except json.JSONDecodeError:
                        log_data["response_body_raw"] = body_str
            except Exception as e:
                logger.warning(f"Could not read response body: {e}")

        try:
            logger.info(f"Response: {json.dumps(log_data, default=str)}")
        except (TypeError, ValueError) as e:
            # Fallback if JSON serialization fails
            logger.info(f"Response: {log_data.get('status_code', 'UNKNOWN')} {log_data.get('path', 'UNKNOWN')} (serialization failed: {e})")


class RequestIDMiddleware(BaseHTTPMiddleware):
    """Middleware to add request IDs for tracing."""

    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        """Add request ID to request and response.

        Args:
            request: The incoming request
            call_next: The next middleware/endpoint

        Returns:
            The response with request ID header
        """
        import uuid

        # Generate unique request ID
        request_id = str(uuid.uuid4())

        # Add to request state
        request.state.request_id = request_id

        # Process request
        response = await call_next(request)

        # Add request ID to response headers
        response.headers["X-Request-ID"] = request_id

        return response