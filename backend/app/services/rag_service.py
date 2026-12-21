
import json
import re

from sqlalchemy.orm import Session

from app.services.semantic_search import semantic_search
from app.services.web_search_service import web_search
from app.services.llm_service import generate_response


COMPANY_MARKER = "===COMPANY_ANSWER==="

COMBINED_MARKER = "===COMBINED_ANSWER==="

NO_COMPANY_ANSWER = (
    "I couldn't find the answer in the provided company documents."
)


def build_company_context(
    company_results: list[dict],
) -> str:

    if not company_results:
        return "NO COMPANY INFORMATION FOUND."

    context_parts = []

    for index, result in enumerate(
        company_results,
        start=1,
    ):

        context_parts.append(
            f"""
Company Document Result {index}

Document ID:
{result["document_id"]}

Document:
{result["document_name"]}

Chunk ID:
{result["chunk_id"]}

Chunk Index:
{result["chunk_index"]}

Similarity:
{result["similarity"]:.4f}

Content:
{result["content"]}
""".strip()
        )

    return "\n\n".join(context_parts)


def build_web_context(
    web_results: list[dict],
) -> str:

    if not web_results:
        return "NO WEB INFORMATION FOUND."

    context_parts = []

    for index, result in enumerate(
        web_results,
        start=1,
    ):

        context_parts.append(
            f"""
Web Result {index}

Title:
{result["title"]}

URL:
{result["url"]}

Information:
{result["snippet"]}
""".strip()
        )

    return "\n\n".join(context_parts)


def build_prompt(
    question: str,
    company_results: list[dict],
    web_results: list[dict],
    conversation_history: list[dict] | None = None,
) -> tuple[str, str]:

    company_context = build_company_context(
        company_results
    )

    web_context = build_web_context(
        web_results
    )

    # Previous conversation messages
    if conversation_history:
        history_context = "\n\n".join(
            [
                f"{message['role'].upper()}: {message['content']}"
                for message in conversation_history[-10:]
            ]
        )
    else:
        history_context = "NO PREVIOUS CONVERSATION."

    system_prompt = """
You are an enterprise AI assistant.

You must produce TWO separate answers.

==================================================
1. COMPANY ANSWER
==================================================

The COMPANY ANSWER must be based ONLY on the
provided COMPANY DOCUMENT CONTEXT.

STRICT RULES:

- Use only information explicitly present in the
  company document context.
- Do not use general knowledge.
- Do not use web information.
- Do not infer missing information.
- Do not add examples that are not present.
- Do not add algorithms, concepts, definitions,
  explanations, or categories from your own knowledge.
- Preserve the terminology used by the company document.
- Preserve the organization of the company document.
- If the question asks for a list, use only the items
  actually present in the company document.
- You may combine multiple company chunks.
- A semantic match is NOT proof that the company
  document contains the answer.

For example:

If the company document only contains:

Machine Learning
K-Nearest Neighbors
Decision Trees

and the user asks:

"What is K-Nearest Neighbors?"

you MUST NOT create a definition of KNN from general
knowledge.

Instead return exactly:

I couldn't find the answer in the provided company documents.

Likewise, if the document contains:

Machine Learning
What is Machine Learning?

but does not contain an actual explanation or definition,
do not invent the definition.

Return:

I couldn't find the answer in the provided company documents.

==================================================
2. COMBINED ANSWER
==================================================

The COMBINED ANSWER may use:

- company document information
- web information
- general knowledge

Rules:

- Prefer company information when the question is
  answered by company documents.
- Prefer web information for current or time-sensitive
  questions.
- Use general knowledge when company information is
  insufficient and web information is unavailable.
- Do not invent facts.
- Answer the user's exact question.
- Use conversation history to understand follow-up
  questions and references.
- Keep the answer concise but useful.

==================================================
3. OUTPUT FORMAT
==================================================

Return EXACTLY:

===COMPANY_ANSWER===
<company answer>

===COMBINED_ANSWER===
<combined answer>

Do not return JSON.

Do not add any text before
===COMPANY_ANSWER===.
""".strip()

    user_prompt = f"""
CONVERSATION HISTORY:

{history_context}

==================================================
CURRENT USER QUESTION:

{question}

==================================================
COMPANY DOCUMENT CONTEXT
==================================================

{company_context}

==================================================
WEB INFORMATION
==================================================

{web_context}

==================================================
FINAL INSTRUCTIONS
==================================================

Generate the two answers.

COMPANY_ANSWER:

Use ONLY the company document context.

If the company document context does not explicitly
support the answer, return exactly:

I couldn't find the answer in the provided company documents.

COMBINED_ANSWER:

Answer using company information, web information,
conversation history, and general knowledge where appropriate.

Return the required marker format.
""".strip()

    return (
        system_prompt,
        user_prompt,
    )


def parse_llm_response(
    response: str,
) -> tuple[str, str]:

    response = response.strip()

    if COMPANY_MARKER not in response:

        raise RuntimeError(
            "LLM response did not contain "
            "COMPANY_ANSWER marker."
        )

    if COMBINED_MARKER not in response:

        raise RuntimeError(
            "LLM response did not contain "
            "COMBINED_ANSWER marker."
        )

    company_part, combined_part = response.split(
        COMBINED_MARKER,
        1,
    )

    company_answer = company_part.split(
        COMPANY_MARKER,
        1,
    )[1].strip()

    combined_answer = combined_part.strip()

    return (
        company_answer,
        combined_answer,
    )


def build_company_sources(
    company_results: list[dict],
) -> list[dict]:

    sources = []

    for result in company_results:

        content = result.get("content", "").strip()

        # Keep the source excerpt short
        max_excerpt_length = 600

        if len(content) > max_excerpt_length:
            content = (
                content[:max_excerpt_length].rsplit(" ", 1)[0]
                + "..."
            )

        sources.append(
            {
                "document_id": result["document_id"],
                "document_name": result["document_name"],
                "chunk_id": result["chunk_id"],
                "chunk_index": result["chunk_index"],
                "similarity": result["similarity"],
                "content": content,
            }
        )

    return sources


def build_web_sources(
    web_results: list[dict],
) -> list[dict]:

    return [
        {
            "title": result["title"],
            "url": result["url"],
            "snippet": result["snippet"],
        }
        for result in web_results
    ]

def decide_retrieval(
    question: str,
    company_results: list[dict],
    conversation_history: list[dict] | None = None,
) -> dict:
    """
    Ask the LLM whether company documents are sufficient
    or whether external web information is required.
    """

    company_context = build_company_context(company_results)

    history_context = "NO PREVIOUS CONVERSATION."

    if conversation_history:
        history_context = "\n\n".join(
            f"{message['role'].upper()}: {message['content']}"
            for message in conversation_history[-10:]
        )

    system_prompt = """
You are an information retrieval decision engine.

Your task is to decide which information sources are
required to answer the user's question.

Available decisions:

1. COMPANY_ONLY
   Use when the supplied company documents contain
   enough information to answer the question.

2. WEB_SEARCH
   Use when company documents do not contain enough
   information and external information is required.

3. COMPANY_AND_WEB
   Use when company documents contain some useful
   information, but external information is also needed.

IMPORTANT RULES:

- Evaluate the actual content, not just similarity scores.
- A semantically related chunk is not necessarily an answer.
- If company information is incomplete, select WEB_SEARCH
  or COMPANY_AND_WEB.
- If the user asks for live, current, latest, or external
  information, select WEB_SEARCH or COMPANY_AND_WEB.
- Use conversation history to understand follow-up questions.
- Never assume that a document contains information
  that is not actually present.
- When uncertain, prefer searching the web.

Return ONLY valid JSON in this exact format:

{
    "decision": "COMPANY_ONLY",
    "reason": "Short explanation"
}

Do not return Markdown or any other text.
""".strip()

    user_prompt = f"""
CONVERSATION HISTORY:
{history_context}

USER QUESTION:
{question}

COMPANY DOCUMENT CHUNKS:
{company_context}

Evaluate whether the company documents sufficiently
answer the user's question.

Return the required JSON decision.
""".strip()

    raw_response = generate_response(
        prompt=user_prompt,
        system_prompt=system_prompt,
    )

    try:
        match = re.search(
            r"\{.*\}",
            raw_response,
            re.DOTALL,
        )

        if not match:
            raise ValueError("No JSON found in LLM response.")

        result = json.loads(match.group(0))

        decision = result.get("decision")

        if decision not in {
            "COMPANY_ONLY",
            "WEB_SEARCH",
            "COMPANY_AND_WEB",
        }:
            raise ValueError("Invalid retrieval decision.")

        return {
            "decision": decision,
            "reason": result.get("reason", ""),
        }

    except (json.JSONDecodeError, ValueError, TypeError):
        # Safe fallback: search externally rather than
        # incorrectly assuming company documents are sufficient.
        return {
            "decision": (
                "COMPANY_AND_WEB"
                if company_results
                else "WEB_SEARCH"
            ),
            "reason": "Retrieval evaluation was uncertain.",
        }



def rag_answer(
    db: Session,
    user_id: int,
    question: str,
    top_k: int = 10,
    similarity_threshold: float = 0.55,
    conversation_history: list[dict] | None = None,
) -> dict:

    if not question or not question.strip():
        raise ValueError("Question cannot be empty.")

    # 1. Retrieve company document chunks
    company_results = semantic_search(
    db=db,
    user_id=user_id,
    query=question,
    top_k=top_k,
    similarity_threshold=similarity_threshold,
    diversify_documents=True,
)

    # 2. Let the LLM evaluate retrieval sufficiency
    retrieval_decision = decide_retrieval(
        question=question,
        company_results=company_results,
        conversation_history=conversation_history,
    )

    decision = retrieval_decision["decision"]

    print(
        f"Retrieval decision: {decision} | "
        f"Reason: {retrieval_decision['reason']}"
    )

    # 3. Select company context
    if decision in {
        "COMPANY_ONLY",
        "COMPANY_AND_WEB",
    }:
        company_context_results = company_results
    else:
        company_context_results = []

    # 4. Search the web when required
    web_results = []
    web_search_error = None

    if decision in {
        "WEB_SEARCH",
        "COMPANY_AND_WEB",
    }:
        try:
            web_results = web_search(
                query=question,
                max_results=10,
            )

            print(f"Web search returned {len(web_results)} results.")

        except Exception as error:
            web_search_error = str(error)
            print(f"Web search failed: {web_search_error}")

    # 5. Build final answer prompt
    system_prompt, user_prompt = build_prompt(
        question=question,
        company_results=company_context_results,
        web_results=web_results,
        conversation_history=conversation_history,
    )

    if web_search_error:
        user_prompt += f"""

WEB SEARCH STATUS:
External web search was attempted but failed.

Error:
{web_search_error}

IMPORTANT:
Do not pretend that web information was retrieved.
Clearly tell the user that external search is unavailable.
Do not invent current facts.
"""

    elif decision in {"WEB_SEARCH", "COMPANY_AND_WEB"} and not web_results:
        user_prompt += """

WEB SEARCH STATUS:
External search completed but returned no usable results.

Do not pretend that external information was retrieved.
Clearly explain that no usable web results were found.
"""

    # 6. Generate final answer
    raw_response = generate_response(
        prompt=user_prompt,
        system_prompt=system_prompt,
    )

    # 7. Parse the two answers
    try:
        company_answer, combined_answer = parse_llm_response(
            raw_response
        )

    except RuntimeError:
        company_answer = (
            NO_COMPANY_ANSWER
            if not company_context_results
            else "I couldn't format the company answer correctly."
        )

        combined_answer = raw_response.strip()

    # 8. Guarantee company answer remains document-only
    if not company_context_results:
        company_answer = NO_COMPANY_ANSWER

    # 9. Build company sources
    company_sources = build_company_sources(
        company_context_results
    )

    # 10. Build web sources
    web_sources = build_web_sources(
        web_results
    )

    # 11. Determine source type
    if company_context_results and web_results:
        source_type = "company_web_and_general"

    elif company_context_results:
        source_type = "company_and_general"

    elif web_results:
        source_type = "web_and_general"

    else:
        source_type = "general"

    # 12. Return final response
    return {
        "question": question,

        "company_answer": {
            "answer": company_answer,
            "sources": company_sources,
        },

        "combined_answer": {
            "answer": combined_answer,
            "source_type": source_type,
            "company_sources": company_sources,
            "web_sources": web_sources,
        },
    }
