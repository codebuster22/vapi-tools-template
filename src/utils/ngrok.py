"""Ngrok tunnel utility for exposing local server to the internet."""

import os
import logging
from typing import Optional
import ngrok

logger = logging.getLogger(__name__)


class NgrokTunnel:
    """Manage ngrok tunnel for local server."""

    def __init__(self, auth_token: Optional[str] = None):
        """Initialize ngrok tunnel manager.

        Args:
            auth_token: Ngrok auth token. If not provided, will try to get from environment.
        """
        self.auth_token = auth_token or os.getenv("NGROK_AUTHTOKEN")
        self.listener = None

    def start_tunnel(self, port: int = 8000, protocol: str = "http") -> str:
        """Start ngrok tunnel for the specified port.

        Args:
            port: Local port to tunnel
            protocol: Protocol to use (http, https, tcp)

        Returns:
            Public URL of the tunnel

        Raises:
            Exception: If tunnel creation fails
        """
        try:
            logger.info(f"Starting ngrok tunnel for port {port}...")

            # Create tunnel using the official ngrok Python SDK
            self.listener = ngrok.forward(
                f"localhost:{port}",
                authtoken=self.auth_token,
                authtoken_from_env=not bool(self.auth_token),  # Use env if no token provided
                proto=protocol
            )

            public_url = self.listener.url()

            logger.info(f"Ngrok tunnel established!")
            logger.info(f"Local server: http://localhost:{port}")
            logger.info(f"Public URL: {public_url}")
            logger.info(f"Ngrok dashboard: http://localhost:4040")

            return public_url

        except Exception as e:
            logger.error(f"Failed to create ngrok tunnel: {e}")
            raise

    def stop_tunnel(self):
        """Stop the ngrok tunnel."""
        if self.listener:
            try:
                # The official SDK handles cleanup automatically
                # Just close the listener
                if hasattr(self.listener, 'close'):
                    self.listener.close()
                self.listener = None
                logger.info("Ngrok tunnel stopped")
            except Exception as e:
                logger.error(f"Error stopping ngrok tunnel: {e}")

    def get_public_url(self) -> Optional[str]:
        """Get the public URL of the active tunnel.

        Returns:
            Public URL if tunnel is active, None otherwise
        """
        if self.listener:
            return self.listener.url()
        return None

    def is_tunnel_active(self) -> bool:
        """Check if tunnel is currently active.

        Returns:
            True if tunnel is active, False otherwise
        """
        return self.listener is not None

    def __enter__(self):
        """Context manager entry."""
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit - cleanup tunnel."""
        self.stop_tunnel()


def create_tunnel(port: int = 8000, auth_token: Optional[str] = None) -> NgrokTunnel:
    """Convenience function to create and start an ngrok tunnel.

    Args:
        port: Local port to tunnel
        auth_token: Ngrok auth token

    Returns:
        NgrokTunnel instance with active tunnel
    """
    tunnel_manager = NgrokTunnel(auth_token)
    tunnel_manager.start_tunnel(port)
    return tunnel_manager


def get_webhook_url(port: int = 8000, auth_token: Optional[str] = None) -> str:
    """Get webhook URL for Vapi integration.

    Args:
        port: Local port where server is running
        auth_token: Ngrok auth token

    Returns:
        Full webhook URL for Vapi
    """
    tunnel_manager = NgrokTunnel(auth_token)
    public_url = tunnel_manager.start_tunnel(port)
    webhook_url = f"{public_url}/webhook/vapi"

    logger.info(f"Webhook URL for Vapi: {webhook_url}")
    return webhook_url