
from unittest.mock import patch

from app.services.agent.orchestrator import AIOrchestrator


class FakeRegistry:
    def list_tools(self):
        return [
            {
                "name": "company_search",
                "description": "Search company documents",
            }
        ]

    def execute(self, tool_name, arguments):
        return [
            {
                "document_id": 5,
                "document_name": "machine-learning.pdf",
                "chunk_id": 13,
                "chunk_index": 0,
                "similarity": 0.62,
                "content": "Programming fundamentals and machine learning.",
            }
        ]


def test_company_answer_uses_only_company_documents():
    registry = FakeRegistry()
    orchestrator = AIOrchestrator(registry)

    llm_response = (
        '{"answer": "The document covers programming fundamentals."}'
    )

    with patch(
        "app.services.agent.orchestrator.generate_response",
        return_value=llm_response,
    ):
        answer = orchestrator.generate_company_answer(
            question="What does the document cover?",
            tool_results=[
                {
                    "tool": "company_search",
                    "result": [
                        {
                            "document_name": "machine-learning.pdf",
                            "content": "Programming fundamentals.",
                        }
                    ],
                }
            ],
        )

    assert "programming fundamentals" in answer.lower()


def test_company_answer_returns_fallback_without_company_results():
    orchestrator = AIOrchestrator(FakeRegistry())

    answer = orchestrator.generate_company_answer(
        question="What is machine learning?",
        tool_results=[],
    )

    assert answer == (
        "I couldn't find the answer in the provided company documents."
    )


def test_company_answer_rejects_invalid_llm_response():
    orchestrator = AIOrchestrator(FakeRegistry())

    with patch(
        "app.services.agent.orchestrator.generate_response",
        return_value="invalid response",
    ):
        answer = orchestrator.generate_company_answer(
            question="What does the document cover?",
            tool_results=[
                {
                    "tool": "company_search",
                    "result": [
                        {
                            "document_name": "machine-learning.pdf",
                            "content": "Programming fundamentals.",
                        }
                    ],
                }
            ],
        )

    assert answer == (
        "I couldn't find the answer in the provided company documents."
    )


def test_company_answer_ignores_web_results():
    orchestrator = AIOrchestrator(FakeRegistry())

    with patch(
        "app.services.agent.orchestrator.generate_response",
        return_value='{"answer": "Company document information."}',
    ) as mocked_llm:
        answer = orchestrator.generate_company_answer(
            question="Explain the document.",
            tool_results=[
                {
                    "tool": "web_search",
                    "result": [
                        {
                            "content": "External web information.",
                        }
                    ],
                }
            ],
        )

    mocked_llm.assert_not_called()

    assert answer == (
        "I couldn't find the answer in the provided company documents."
    )
