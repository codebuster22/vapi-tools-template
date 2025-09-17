#!/usr/bin/env python3
"""Examples demonstrating Vapi schema generation using docstrings.

This file shows how the @vapi_function decorator automatically extracts
descriptions from Python docstrings, with optional overrides.
"""

import json
from typing import Dict, Any, Optional, List
import os
import sys
from pathlib import Path

# Add src to path
sys.path.append(str(Path(__file__).parent.parent / "src"))

from services.vapi_schema import vapi_function, get_function_schema
from services.functions import function_registry
from utils.ngrok import NgrokTunnel


# Example 1: Pure Docstring Approach (Most Common Case)
@vapi_function()  # Clean decorator - no parameters needed!
def get_weather(city: str, units: str = "fahrenheit") -> Dict[str, Any]:
    """Get current weather conditions for any city.

    This function retrieves real-time weather information including
    temperature, humidity, and conditions.

    Args:
        city: City name for weather lookup (e.g., 'New York', 'London').
        units: Temperature units - 'celsius', 'fahrenheit', or 'kelvin'.

    Returns:
        Dict containing weather data with temperature and conditions.
    """
    return {
        "city": city,
        "temperature": 72,
        "units": units,
        "condition": "sunny"
    }


# Example 2: Docstring with Vapi-Specific Override
@vapi_function(
    # Override only the main description for Vapi-specific instructions
    description="🌤️ WEATHER TOOL - Use when customer asks 'what's the weather', 'is it cold', 'do I need an umbrella'. Always ask for location if not provided."
)
def check_weather_advanced(
    city: str,
    country: Optional[str] = None,
    include_forecast: bool = False
) -> Dict[str, Any]:
    """Check weather with advanced options.

    Args:
        city: The city to check weather for.
        country: Optional country code for disambiguation (ISO 3166).
        include_forecast: Whether to include 5-day forecast.

    Returns:
        Current weather and optionally forecast data.
    """
    return {"status": "success", "city": city}


# Example 3: Parameter Override for Specific Vapi Context
@vapi_function(
    parameter_descriptions={
        # Override specific parameters with Vapi context
        "calendar_id": "🔗 FROM get_events: Use the 'organizer.email' field from previous call",
        "event_id": "🔗 FROM get_events: Use the 'id' field from the specific appointment"
        # Other parameters will use docstring descriptions
    }
)
def update_appointment(
    calendar_id: str,
    event_id: str,
    summary: Optional[str] = None,
    start_time: Optional[str] = None,
    timezone: Optional[str] = "America/New_York"
) -> Dict[str, Any]:
    """Update an existing calendar appointment.

    Modifies appointment details in the user's calendar. Only provided
    fields will be updated, others remain unchanged.

    Args:
        calendar_id: The calendar containing the appointment.
        event_id: Unique identifier of the appointment to update.
        summary: New title or summary for the appointment.
        start_time: New start time in ISO 8601 format (e.g., 2024-01-15T10:00:00Z).
        timezone: Timezone for the appointment (IANA timezone ID).

    Returns:
        Dict with update status and modified fields.
    """
    return {
        "status": "updated",
        "appointment_id": event_id,
        "modified_fields": [k for k in ["summary", "start_time", "timezone"]
                          if locals().get(k) is not None]
    }


# Example 4: Minimal Docstring (Still Works!)
@vapi_function()
def check_inventory(product_id: str, location: str = "warehouse") -> Dict[str, Any]:
    """Check product inventory levels.

    Args:
        product_id: Product SKU or identifier.
        location: Storage location to check.
    """
    return {"product_id": product_id, "available": True}


# Example 5: No Docstring (Falls Back to Defaults)
@vapi_function()
def simple_function(param1: str, param2: int = 42) -> str:
    # No docstring - will generate defaults
    return f"Processed: {param1} with {param2}"


# Example 6: Complex Function with Rich Docstring
@vapi_function(
    # Can still override if needed for AI-specific instructions
    description="🛒 ORDER TOOL - IMPORTANT: Always verify customer identity before processing. Check inventory before confirming order.",
    max_tokens=1000,  # Limit response size
    strict=True  # Enforce strict parameter validation
)
def process_order(
    customer_id: str,
    items: List[Dict[str, Any]],
    shipping_address: Dict[str, str],
    payment_method: str = "credit_card",
    priority_shipping: bool = False,
    gift_message: Optional[str] = None
) -> Dict[str, Any]:
    """Process a customer order with payment and shipping.

    This function handles the complete order processing workflow including
    inventory validation, payment processing, and shipping arrangement.

    Args:
        customer_id: Unique customer identifier from the CRM system.
        items: List of items to order, each with 'product_id', 'quantity', and optional 'price'.
        shipping_address: Complete shipping address with 'street', 'city', 'state', 'zip', 'country'.
        payment_method: Payment type - 'credit_card', 'paypal', 'bank_transfer', or 'invoice'.
        priority_shipping: Whether to use expedited shipping (additional charges apply).
        gift_message: Optional message to include with gift orders.

    Returns:
        Order confirmation with order_id, total_amount, and estimated_delivery.

    Raises:
        ValueError: If customer_id is invalid or items list is empty.
        PaymentError: If payment processing fails.
    """
    return {
        "order_id": "ORD-12345",
        "status": "confirmed",
        "total": 299.99
    }


def get_webhook_url() -> str:
    """Get the appropriate webhook URL based on environment."""
    environment = os.getenv("ENVIRONMENT", "development").lower()

    if environment == "development":
        port = os.getenv("PORT", "8000")
        return f"http://localhost:{port}/webhook/vapi"

    elif environment == "staging":
        # Use ngrok for staging
        tunnel = NgrokTunnel()
        port = os.getenv("PORT", "8000")
        public_url = tunnel.start_tunnel(port)
        return f"{public_url}/webhook/vapi"

    elif environment == "production":
        base_url = os.getenv("BASE_URL")
        if not base_url:
            raise ValueError("BASE_URL environment variable required for production")
        return f"{base_url.rstrip('/')}/webhook/vapi"

    else:
        # Default to localhost
        return "http://localhost:8000/webhook/vapi"


def main():
    """Demonstrate docstring-based schema generation."""

    print("🚀 Vapi Schema Generation with Docstrings")
    print("=" * 50)

    # Register all functions
    functions = [
        get_weather,
        check_weather_advanced,
        update_appointment,
        check_inventory,
        simple_function,
        process_order
    ]

    for func in functions:
        function_registry.register(func.__name__, func)

    # Get webhook URL (explicit - no magic!)
    try:
        webhook_url = get_webhook_url()
        print(f"\n📍 Using webhook URL: {webhook_url}")
    except Exception as e:
        print(f"\n⚠️  Could not determine webhook URL: {e}")
        webhook_url = "https://example.com/webhook/vapi"  # Fallback for demo
        print(f"📍 Using example URL: {webhook_url}")

    print("\n" + "=" * 50)

    # Example 1: Show how docstrings are used
    print("\n📋 Example 1: Pure Docstring Function")
    print("-" * 40)

    schema = get_function_schema(get_weather, webhook_url)
    print(f"Function: {schema['function']['name']}")
    print(f"Description: {schema['function']['description']}")
    print(f"Parameters:")
    for param, details in schema['function']['parameters']['properties'].items():
        print(f"  - {param}: {details['description']}")

    # Example 2: Show override behavior
    print("\n📋 Example 2: Description Override")
    print("-" * 40)

    schema = get_function_schema(check_weather_advanced, webhook_url)
    print(f"Function: {schema['function']['name']}")
    print(f"Description: {schema['function']['description'][:80]}...")

    # Example 3: Show parameter override
    print("\n📋 Example 3: Parameter Override")
    print("-" * 40)

    schema = get_function_schema(update_appointment, webhook_url)
    print(f"Function: {schema['function']['name']}")
    for param, details in schema['function']['parameters']['properties'].items():
        if param in ["calendar_id", "event_id"]:
            print(f"  - {param}: {details['description'][:60]}... (overridden)")
        else:
            print(f"  - {param}: {details['description'][:60]}... (from docstring)")

    # Example 4: Export all schemas
    print("\n📋 Example 4: Export All Schemas")
    print("-" * 40)

    schemas, saved_path = function_registry.export_vapi_schemas(
        server_url=webhook_url
        # No output_file specified - will use default tool_schemas/ with timestamp
    )

    print(f"Exported {len(schemas)} schemas to {saved_path}")

    # Show summary
    for schema in schemas:
        func_name = schema['function']['name']
        param_count = len(schema['function']['parameters']['properties'])
        required_count = len(schema['function']['parameters'].get('required', []))
        print(f"  ✓ {func_name}: {param_count} params ({required_count} required)")

    # Example 5: Show generated defaults
    print("\n📋 Example 5: Default Generation (No Docstring)")
    print("-" * 40)

    schema = get_function_schema(simple_function, webhook_url)
    print(f"Function: {schema['function']['name']}")
    print(f"Description: {schema['function']['description']} (generated)")
    for param, details in schema['function']['parameters']['properties'].items():
        print(f"  - {param}: {details['description']} (generated)")

    print("\n✅ Docstring-based schema generation complete!")
    print(f"📄 Check {saved_path} for the complete schemas")
    print("\n💡 Key Benefits:")
    print("  • Write normal Python docstrings")
    print("  • Automatic schema generation")
    print("  • Override only when needed for Vapi")
    print("  • Server URL determined at runtime")
    print("  • Auto-generated timestamped filenames")
    print("  • Organized in tool_schemas/ folder")


if __name__ == "__main__":
    main()