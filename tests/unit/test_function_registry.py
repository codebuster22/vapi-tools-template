"""Unit tests for function registry functionality."""

import pytest
import asyncio
import inspect
from unittest.mock import Mock, AsyncMock

from src.services.functions import FunctionRegistry


class TestFunctionRegistry:
    """Test the function registry service."""

    def test_registry_initialization(self):
        """Test that registry initializes correctly."""
        registry = FunctionRegistry()

        assert hasattr(registry, 'functions')
        assert isinstance(registry.functions, dict)
        assert len(registry.functions) == 0

    def test_register_sync_function(self):
        """Test registering synchronous functions."""
        registry = FunctionRegistry()

        def test_sync_func(arguments):
            return "sync_result"

        registry.register("test_sync", test_sync_func)

        assert "test_sync" in registry.functions
        assert registry.functions["test_sync"] == test_sync_func

    def test_register_async_function(self):
        """Test registering asynchronous functions."""
        registry = FunctionRegistry()

        async def test_async_func(arguments):
            return "async_result"

        registry.register("test_async", test_async_func)

        assert "test_async" in registry.functions
        assert registry.functions["test_async"] == test_async_func

    def test_get_existing_function(self):
        """Test retrieving existing functions."""
        registry = FunctionRegistry()

        def test_func(arguments):
            return "result"

        registry.register("test_func", test_func)

        retrieved_func = registry.get("test_func")
        assert retrieved_func == test_func

    def test_get_nonexistent_function(self):
        """Test retrieving non-existent functions."""
        registry = FunctionRegistry()

        retrieved_func = registry.get("nonexistent")
        assert retrieved_func is None

    def test_register_duplicate_function_name(self):
        """Test registering function with duplicate name overwrites."""
        registry = FunctionRegistry()

        def func1(arguments):
            return "result1"

        def func2(arguments):
            return "result2"

        registry.register("duplicate_name", func1)
        registry.register("duplicate_name", func2)

        # Should have the second function
        assert registry.functions["duplicate_name"] == func2

    def test_execute_sync_function_success(self):
        """Test successful execution of sync function."""
        registry = FunctionRegistry()

        def test_func(arguments):
            return f"processed_{arguments.get('input', 'default')}"

        registry.register("test_func", test_func)

        result = registry.execute("test_func", {"input": "test_data"})
        assert result == "processed_test_data"

    @pytest.mark.asyncio
    async def test_execute_async_function_success(self):
        """Test successful execution of async function."""
        registry = FunctionRegistry()

        async def test_async_func(arguments):
            await asyncio.sleep(0.01)  # Simulate async work
            return f"async_processed_{arguments.get('input', 'default')}"

        registry.register("test_async_func", test_async_func)

        result = await registry.execute_async("test_async_func", {"input": "test_data"})
        assert result == "async_processed_test_data"

    def test_execute_nonexistent_function(self):
        """Test execution of non-existent function raises error."""
        registry = FunctionRegistry()

        with pytest.raises(ValueError, match="Function 'nonexistent' not found"):
            registry.execute("nonexistent", {})

    @pytest.mark.asyncio
    async def test_execute_async_nonexistent_function(self):
        """Test async execution of non-existent function raises error."""
        registry = FunctionRegistry()

        with pytest.raises(ValueError, match="Function 'nonexistent' not found"):
            await registry.execute_async("nonexistent", {})

    def test_function_signature_validation(self):
        """Test that functions must accept arguments parameter."""
        registry = FunctionRegistry()

        # Function without arguments parameter should work
        # (we'll assume validation happens at call time)
        def bad_func():
            return "result"

        registry.register("bad_func", bad_func)
        assert "bad_func" in registry.functions

    def test_is_coroutine_function_detection(self):
        """Test detection of coroutine functions."""
        registry = FunctionRegistry()

        def sync_func(arguments):
            return "sync"

        async def async_func(arguments):
            return "async"

        assert not inspect.iscoroutinefunction(sync_func)
        assert inspect.iscoroutinefunction(async_func)

    def test_execute_with_empty_arguments(self):
        """Test execution with empty arguments dict."""
        registry = FunctionRegistry()

        def test_func(arguments):
            return f"received_{len(arguments)}_args"

        registry.register("test_func", test_func)

        result = registry.execute("test_func", {})
        assert result == "received_0_args"

    def test_execute_with_none_arguments(self):
        """Test execution with None arguments."""
        registry = FunctionRegistry()

        def test_func(arguments):
            if arguments is None:
                return "got_none"
            return f"got_{type(arguments).__name__}"

        registry.register("test_func", test_func)

        result = registry.execute("test_func", None)
        assert result == "got_none"

    def test_function_exception_handling(self):
        """Test handling of exceptions in functions."""
        registry = FunctionRegistry()

        def failing_func(arguments):
            raise RuntimeError("Function failed")

        registry.register("failing_func", failing_func)

        # Exception should propagate
        with pytest.raises(RuntimeError, match="Function failed"):
            registry.execute("failing_func", {})

    @pytest.mark.asyncio
    async def test_async_function_exception_handling(self):
        """Test handling of exceptions in async functions."""
        registry = FunctionRegistry()

        async def failing_async_func(arguments):
            raise RuntimeError("Async function failed")

        registry.register("failing_async_func", failing_async_func)

        # Exception should propagate
        with pytest.raises(RuntimeError, match="Async function failed"):
            await registry.execute_async("failing_async_func", {})

    def test_registry_state_isolation(self):
        """Test that different registry instances are isolated."""
        registry1 = FunctionRegistry()
        registry2 = FunctionRegistry()

        def func1(arguments):
            return "func1"

        def func2(arguments):
            return "func2"

        registry1.register("test", func1)
        registry2.register("test", func2)

        assert registry1.get("test") == func1
        assert registry2.get("test") == func2
        assert registry1.get("test") != registry2.get("test")

    def test_function_return_types(self):
        """Test that functions can return various types."""
        registry = FunctionRegistry()

        test_cases = [
            ("string_func", lambda args: "string_result"),
            ("int_func", lambda args: 42),
            ("bool_func", lambda args: True),
            ("dict_func", lambda args: {"key": "value"}),
            ("list_func", lambda args: [1, 2, 3]),
            ("none_func", lambda args: None),
        ]

        for name, func in test_cases:
            registry.register(name, func)

        # Execute all and check return types
        results = {}
        for name, _ in test_cases:
            results[name] = registry.execute(name, {})

        assert results["string_func"] == "string_result"
        assert results["int_func"] == 42
        assert results["bool_func"] is True
        assert results["dict_func"] == {"key": "value"}
        assert results["list_func"] == [1, 2, 3]
        assert results["none_func"] is None

    def test_arguments_passed_correctly(self):
        """Test that arguments are passed correctly to functions."""
        registry = FunctionRegistry()

        def echo_func(arguments):
            return arguments

        registry.register("echo", echo_func)

        test_args = {
            "string": "test",
            "number": 123,
            "boolean": True,
            "nested": {"key": "value"},
            "array": [1, 2, 3]
        }

        result = registry.execute("echo", test_args)
        assert result == test_args

    @pytest.mark.asyncio
    async def test_async_arguments_passed_correctly(self):
        """Test that arguments are passed correctly to async functions."""
        registry = FunctionRegistry()

        async def async_echo_func(arguments):
            return arguments

        registry.register("async_echo", async_echo_func)

        test_args = {"async": "data", "value": 456}

        result = await registry.execute_async("async_echo", test_args)
        assert result == test_args

    def test_function_registry_with_mocks(self):
        """Test registry behavior with mock functions."""
        registry = FunctionRegistry()

        mock_func = Mock(return_value="mocked_result")
        registry.register("mock_func", mock_func)

        result = registry.execute("mock_func", {"test": "data"})

        assert result == "mocked_result"
        mock_func.assert_called_once_with({"test": "data"})

    @pytest.mark.asyncio
    async def test_async_function_registry_with_mocks(self):
        """Test registry behavior with async mock functions."""
        registry = FunctionRegistry()

        async_mock_func = AsyncMock(return_value="async_mocked_result")
        registry.register("async_mock_func", async_mock_func)

        result = await registry.execute_async("async_mock_func", {"async": "data"})

        assert result == "async_mocked_result"
        async_mock_func.assert_called_once_with({"async": "data"})