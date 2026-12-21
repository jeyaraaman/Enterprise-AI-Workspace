
from unittest.mock import patch

from app.services.agent.tool_setup import build_tool_registry


def test_build_tool_registry_registers_both_tools():
    registry = build_tool_registry(db="fake_db", user_id=7)

    tools = registry.list_tools()

    tool_names = [tool["name"] for tool in tools]

    assert "company_search" in tool_names
    assert "web_search" in tool_names
    assert len(tools) == 2


def test_company_search_uses_correct_database_and_user():
    fake_db = object()
    user_id = 7

    registry = build_tool_registry(db=fake_db, user_id=user_id)

    with patch(
        "app.services.agent.tool_setup.search_company_documents",
        return_value=[{"content": "Test document"}],
    ) as mocked_search:

        result = registry.execute(
            "company_search",
            {"query": "machine learning"},
        )

    mocked_search.assert_called_once_with(
        db=fake_db,
        user_id=7,
        query="machine learning",
        top_k=5,
        similarity_threshold=0.55,
        diversify_documents=True,
    )

    assert result == [{"content": "Test document"}]


def test_company_search_forwards_custom_parameters():
    registry = build_tool_registry(db="fake_db", user_id=9)

    with patch(
        "app.services.agent.tool_setup.search_company_documents",
        return_value=[],
    ) as mocked_search:

        registry.execute(
            "company_search",
            {
                "query": "Python fundamentals",
                "top_k": 3,
                "similarity_threshold": 0.7,
            },
        )

    mocked_search.assert_called_once_with(
        db="fake_db",
        user_id=9,
        query="Python fundamentals",
        top_k=3,
        similarity_threshold=0.7,
        diversify_documents=True,
    )


def test_company_search_always_enables_document_diversity():
    registry = build_tool_registry(db="fake_db", user_id=3)

    with patch(
        "app.services.agent.tool_setup.search_company_documents",
        return_value=[],
    ) as mocked_search:

        registry.execute(
            "company_search",
            {"query": "machine learning"},
        )

    assert mocked_search.call_args.kwargs["diversify_documents"] is True



def test_web_search_is_registered_and_executed():
    with patch(
        "app.services.agent.tool_setup.search_web",
        return_value=[{"title": "Test web result"}],
    ) as mocked_search:

        registry = build_tool_registry(db="fake_db", user_id=7)

        result = registry.execute(
            "web_search",
            {"query": "latest AI developments"},
        )

    mocked_search.assert_called_once_with(
        query="latest AI developments"
    )

    assert result == [{"title": "Test web result"}]



def test_company_search_does_not_use_another_users_id():
    registry = build_tool_registry(db="fake_db", user_id=15)

    with patch(
        "app.services.agent.tool_setup.search_company_documents",
        return_value=[],
    ) as mocked_search:

        registry.execute(
            "company_search",
            {"query": "company policies"},
        )

    assert mocked_search.call_args.kwargs["user_id"] == 15
