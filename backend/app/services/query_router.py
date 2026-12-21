import re

from app.services.relevance_service import is_company_relevant


CURRENT_KEYWORDS = [
    "latest",
    "current",
    "currently",
    "today",
    "tonight",
    "yesterday",
    "tomorrow",
    "recent",
    "recently",
    "newest",
    "updated",
    "update",
    "news",
    "breaking",
    "this week",
    "this month",
    "this year",
    "price",
    "prices",
    "stock price",
    "share price",
    "exchange rate",
    "weather",
    "release",
    "released",
    "version",
    "availability",
    "schedule",
    "deadline",
    "market",
]


def is_current_question(question: str) -> bool:
    normalized = question.lower().strip()

    for keyword in CURRENT_KEYWORDS:
        if keyword in normalized:
            return True

    if re.search(r"\b20\d{2}\b", normalized):
        return True

    return False


def route_query(
    question: str,
    company_results: list[dict] | None = None,
) -> dict:

    if not question or not question.strip():
        raise ValueError("Question cannot be empty.")

    company_results = company_results or []

    company_found = False

    if company_results:
        company_found = is_company_relevant(
            question=question,
            company_results=company_results,
        )

    current_question = is_current_question(question)

    if company_found:
        if current_question:
            return {
                "route": "company_and_web",
                "use_web": True,
                "reason": (
                    "Relevant company information was found, "
                    "and the question may require current external information."
                ),
            }

        return {
            "route": "company",
            "use_web": False,
            "reason": (
                "Relevant company information was found "
                "and the question does not appear to require current web information."
            ),
        }

    if current_question:
        return {
            "route": "web_and_general",
            "use_web": True,
            "reason": (
                "No answerable company information was found, "
                "and the question appears to require current information."
            ),
        }

    return {
        "route": "general",
        "use_web": False,
        "reason": (
            "No answerable company information was found, "
            "and the question appears to be answerable using general knowledge."
        ),
    }