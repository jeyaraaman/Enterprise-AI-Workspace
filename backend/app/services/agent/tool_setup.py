
from app.services.agent.tool_registry import ToolRegistry
from app.services.tools.company_search import search_company_documents
from app.services.tools.web_search import search_web


def build_tool_registry(db, user_id: int) -> ToolRegistry:
    registry = ToolRegistry()

    registry.register(
        name="company_search",
        description="Search uploaded company documents using semantic search.",
        function=lambda query, top_k=5, similarity_threshold=0.55:
            search_company_documents(
                db=db,
                user_id=user_id,
                query=query,
                top_k=top_k,
                similarity_threshold=similarity_threshold,
                diversify_documents=True,
            ),
    )

    registry.register(
        name="web_search",
        description="Search the internet for current information.",
        function=search_web,
    )

    return registry
