
import pytest

from app.services.agent.tool_registry import ToolRegistry


def test_register_tool_successfully():
    registry = ToolRegistry()

    registry.register(
        name="calculator",
        description="Performs calculations",
        function=lambda value: value * 2,
    )

    tool = registry.get_tool("calculator")

    assert tool is not None
    assert tool["description"] == "Performs calculations"


def test_register_tool_rejects_empty_name():
    registry = ToolRegistry()

    with pytest.raises(ValueError, match="Tool name cannot be empty"):
        registry.register("", "Description", lambda: None)


def test_register_tool_rejects_whitespace_name():
    registry = ToolRegistry()

    with pytest.raises(ValueError, match="Tool name cannot be empty"):
        registry.register("   ", "Description", lambda: None)


def test_register_tool_rejects_duplicate_name():
    registry = ToolRegistry()

    registry.register("calculator", "First tool", lambda: 1)

    with pytest.raises(ValueError, match="Tool already registered"):
        registry.register("calculator", "Second tool", lambda: 2)


def test_register_tool_rejects_non_callable():
    registry = ToolRegistry()

    with pytest.raises(ValueError, match="callable"):
        registry.register("invalid", "Invalid tool", None)


def test_get_unknown_tool_returns_none():
    registry = ToolRegistry()

    assert registry.get_tool("unknown") is None


def test_list_tools_returns_registered_tools():
    registry = ToolRegistry()

    registry.register(
        "calculator",
        "Calculation tool",
        lambda value: value * 2,
    )

    registry.register(
        "search",
        "Search tool",
        lambda query, max_results=5: [],
    )

    tools = registry.list_tools()

    assert len(tools) == 2

    assert tools[0]["name"] == "calculator"
    assert tools[0]["description"] == "Calculation tool"
    assert tools[0]["parameters"][0]["name"] == "value"
    assert tools[0]["parameters"][0]["required"] is True

    assert tools[1]["name"] == "search"
    assert tools[1]["parameters"] == [
        {
            "name": "query",
            "type": "any",
            "required": True,
        },
        {
            "name": "max_results",
            "type": "any",
            "required": False,
            "default": 5,
        },
    ]


def test_execute_tool_with_arguments():
    registry = ToolRegistry()

    registry.register(
        "calculator",
        "Multiplies two numbers",
        lambda a, b: a * b,
    )

    result = registry.execute(
        "calculator",
        {"a": 5, "b": 4},
    )

    assert result == 20


def test_execute_tool_without_arguments():
    registry = ToolRegistry()

    registry.register(
        "greeting",
        "Returns greeting",
        lambda: "Hello",
    )

    assert registry.execute("greeting") == "Hello"


def test_execute_tool_rejects_missing_required_argument():
    registry = ToolRegistry()

    registry.register(
        "search",
        "Search documents",
        lambda query: [],
    )

    with pytest.raises(ValueError, match="Invalid arguments"):
        registry.execute("search", {})


def test_execute_tool_rejects_unexpected_argument():
    registry = ToolRegistry()

    registry.register(
        "search",
        "Search documents",
        lambda query: [],
    )

    with pytest.raises(ValueError, match="Invalid arguments"):
        registry.execute(
            "search",
            {"query": "AI", "unknown": True},
        )


def test_execute_unknown_tool_raises_error():
    registry = ToolRegistry()

    with pytest.raises(ValueError, match="Unknown tool"):
        registry.execute("unknown")


def test_execute_rejects_non_dictionary_arguments():
    registry = ToolRegistry()

    registry.register("calculator", "Calculation", lambda: None)

    with pytest.raises(ValueError, match="Tool arguments must be a dictionary"):
        registry.execute("calculator", ["invalid"])


def test_get_tool_descriptions():
    registry = ToolRegistry()

    registry.register("company_search", "Search company documents", lambda: None)
    registry.register("web_search", "Search the internet", lambda: None)

    descriptions = registry.get_tool_descriptions()

    assert "- company_search: Search company documents" in descriptions
    assert "- web_search: Search the internet" in descriptions
