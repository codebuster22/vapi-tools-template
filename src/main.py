"""FastAPI application initialization and configuration."""
from dotenv import load_dotenv
load_dotenv()
import os
import logging
import argparse
from contextlib import asynccontextmanager
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.exceptions import RequestValidationError
from pydantic import ValidationError

from src.api import webhook, health
from src.api.exceptions import (
    validation_exception_handler,
    pydantic_validation_exception_handler,
    http_exception_handler,
    general_exception_handler
)
from src.api.middleware import LoggingMiddleware, RequestIDMiddleware
from src.services.functions import function_registry
from src.services.dummy_functions import sync_dummy_function, async_dummy_function_1, async_dummy_function_2
from src.utils.ngrok import NgrokTunnel

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)

logger = logging.getLogger(__name__)

# Create FastAPI application
app = FastAPI(
    title="Vapi Webhook Server",
    description="Webhook server for handling Vapi custom tool calls",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc"
)

# Add exception handlers
app.add_exception_handler(RequestValidationError, validation_exception_handler)
app.add_exception_handler(ValidationError, pydantic_validation_exception_handler)
app.add_exception_handler(HTTPException, http_exception_handler)
app.add_exception_handler(Exception, general_exception_handler)

# Add middleware (order matters - last added runs first)
app.add_middleware(LoggingMiddleware)
app.add_middleware(RequestIDMiddleware)

# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Configure appropriately for production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(webhook.router, tags=["webhook"])
app.include_router(health.router, tags=["health"])


def register_functions():
    """Register dummy functions in the function registry."""
    function_registry.register("sync_dummy_function", sync_dummy_function)
    function_registry.register("async_dummy_function_1", async_dummy_function_1)
    function_registry.register("async_dummy_function_2", async_dummy_function_2)


# Register functions immediately (for tests and direct imports)
register_functions()


@app.on_event("startup")
async def startup_event():
    """Initialize the application on startup."""
    logger.info("Starting Vapi webhook server...")

    # Register dummy functions (may be redundant but ensures they're available)
    register_functions()

    logger.info("Registered 3 dummy functions:")
    logger.info("- sync_dummy_function (synchronous)")
    logger.info("- async_dummy_function_1 (asynchronous)")
    logger.info("- async_dummy_function_2 (asynchronous)")

    logger.info("Vapi webhook server started successfully")


@app.on_event("shutdown")
async def shutdown_event():
    """Clean up on application shutdown."""
    logger.info("Shutting down Vapi webhook server...")


# Global ngrok tunnel instance
ngrok_tunnel = None


def parse_args():
    """Parse command line arguments."""
    parser = argparse.ArgumentParser(description="Run Vapi webhook server")
    parser.add_argument("--host", default="0.0.0.0", help="Host to bind to")
    parser.add_argument("--port", type=int, default=8000, help="Port to bind to")
    parser.add_argument("--reload", action="store_true", help="Enable auto-reload")
    parser.add_argument("--ngrok", action="store_true", help="Start with ngrok tunnel")
    parser.add_argument("--ngrok-token", help="Ngrok auth token (or set NGROK_AUTHTOKEN env var)")
    return parser.parse_args()


def setup_ngrok_tunnel(port: int, auth_token: str = None) -> NgrokTunnel:
    """Setup ngrok tunnel for the server.

    Args:
        port: Port the server will run on
        auth_token: Ngrok auth token

    Returns:
        NgrokTunnel instance
    """
    global ngrok_tunnel

    # Get auth token from argument or environment
    token = auth_token or os.getenv("NGROK_AUTHTOKEN")

    print(f"Token: {token}")

    try:
        ngrok_tunnel = NgrokTunnel(token)
        public_url = ngrok_tunnel.start_tunnel(port)

        logger.info("=" * 60)
        logger.info("🚀 NGROK TUNNEL ACTIVE")
        logger.info("=" * 60)
        logger.info(f"📍 Local server: http://localhost:{port}")
        logger.info(f"🌐 Public URL: {public_url}")
        logger.info(f"📋 Webhook URL for Vapi: {public_url}/webhook/vapi")
        logger.info(f"🎛️  Ngrok dashboard: http://localhost:4040")
        logger.info("=" * 60)

        return ngrok_tunnel

    except Exception as e:
        logger.error(f"Failed to start ngrok tunnel: {e}")
        logger.error("Server will start without tunnel")
        return None


def cleanup_ngrok():
    """Cleanup ngrok tunnel on shutdown."""
    global ngrok_tunnel
    if ngrok_tunnel:
        logger.info("Stopping ngrok tunnel...")
        ngrok_tunnel.stop_tunnel()
        ngrok_tunnel = None


if __name__ == "__main__":
    import uvicorn
    import signal
    import sys

    # Parse command line arguments
    args = parse_args()

    # Setup signal handlers for cleanup
    def signal_handler(sig, frame):
        logger.info("Received shutdown signal")
        cleanup_ngrok()
        sys.exit(0)

    signal.signal(signal.SIGINT, signal_handler)
    signal.signal(signal.SIGTERM, signal_handler)

    try:
        # Setup ngrok tunnel if requested
        if args.ngrok:
            setup_ngrok_tunnel(args.port, args.ngrok_token)

        # Start the server
        logger.info(f"Starting server on {args.host}:{args.port}")
        if not args.ngrok:
            logger.info("=" * 60)
            logger.info("🚀 SERVER STARTING")
            logger.info("=" * 60)
            logger.info(f"📍 Local server: http://{args.host}:{args.port}")
            logger.info(f"📋 Webhook URL: http://{args.host}:{args.port}/webhook/vapi")
            logger.info(f"📖 API docs: http://{args.host}:{args.port}/docs")
            logger.info("=" * 60)

        uvicorn.run(
            app,
            host=args.host,
            port=args.port,
            reload=args.reload
        )

    except KeyboardInterrupt:
        logger.info("Server interrupted by user")
    except Exception as e:
        logger.error(f"Server error: {e}")
    finally:
        cleanup_ngrok()