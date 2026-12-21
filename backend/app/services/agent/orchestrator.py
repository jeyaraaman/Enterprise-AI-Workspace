import json
import re

from app.services.agent.source_extractor import (
    extract_sources,
    rank_web_sources,
)
from app.services.agent.tool_registry import ToolRegistry
from app.services.llm_service import generate_response


class AIOrchestrator:

    def __init__(
        self,
        registry: ToolRegistry,
        max_tool_calls: int = 5,
    ):
        self.registry = registry
        self.max_tool_calls = max_tool_calls

    def _parse_json_response(self, raw_response: str) -> dict:
        """Safely parse a JSON response from the LLM."""

        if not raw_response or not raw_response.strip():
            raise ValueError("AI returned an empty response.")

        response = raw_response.strip()

        response = re.sub(
            r"^```(?:json)?\s*|\s*```$",
            "",
            response,
            flags=re.IGNORECASE,
        ).strip()

        decoder = json.JSONDecoder()
        start = response.find("{")

        if start == -1:
            raise ValueError("AI returned invalid JSON.")

        result, _ = decoder.raw_decode(response[start:])

        if not isinstance(result, dict):
            raise ValueError("Response must be a JSON object.")

        return result

    def generate_company_answer(
        self,
        question: str,
        tool_results: list[dict],
        conversation_history: list[dict] | None = None,
    ) -> str:
        """Generate an answer using company documents only."""

        company_results = []

        for item in tool_results:
            if item.get("tool") == "company_search":
                results = item.get("result", [])

                if isinstance(results, list):
                    company_results.extend(results)

        if not company_results:
            return (
                "I couldn't find the answer in the "
                "provided company documents."
            )

        context = "\n\n".join(
            f"""
Document: {item.get("document_name", "")}
Content:
{item.get("content", "")}
""".strip()
            for item in company_results
        )

        prompt = f"""
CONVERSATION HISTORY:
{json.dumps((conversation_history or [])[-10:], ensure_ascii=False)}

USER QUESTION:
{question}

COMPANY DOCUMENT CONTENT:
{context}

Answer using ONLY the supplied company document content.

STRICT RULES:
- Never use general knowledge or web information.
- Never invent missing facts.
- Do not infer information not explicitly supported.
- Do not add projects, skills, dates, numbers or experience
  that are not present in the supplied content.
- If the documents do not contain the answer, return exactly:
  I couldn't find the answer in the provided company documents.

Return ONLY valid JSON:
{{"answer": "Your company-only answer"}}
""".strip()

        system_prompt = """
You are a strict company-document question-answering assistant.
Use only the supplied company document content.
Never add facts from your own knowledge.
Return valid JSON with one string field named answer.
""".strip()

        raw_response = generate_response(
            prompt=prompt,
            system_prompt=system_prompt,
        )

        try:
            result = self._parse_json_response(raw_response)
            answer = result.get("answer")

            if not isinstance(answer, str) or not answer.strip():
                raise ValueError("Invalid company answer.")

            return answer.strip()

        except (ValueError, AttributeError):
            return (
                "I couldn't find the answer in the "
                "provided company documents."
            )

    def generate_web_grounded_answer(
        self,
        question: str,
        tool_results: list[dict],
        conversation_history: list[dict] | None = None,
    ) -> str:
        """Generate an answer using balanced, question-relevant web evidence."""

        web_results = []

        for item in tool_results:
            if not isinstance(item, dict):
                continue

            if item.get("tool") == "web_search":
                results = item.get("result", [])
                if isinstance(results, list):
                    web_results.extend(results)

        stop_words = {
            "the", "and", "for", "that", "with", "from", "this",
            "what", "when", "where", "which", "will", "would",
            "could", "should", "about", "into", "their", "there",
            "have", "has", "been", "being", "are", "was", "were",
            "how", "why", "who", "can", "does", "did", "its",
            "than", "then", "also", "such", "more", "most",
            "some", "many", "each", "other", "across", "between",
            "explain", "compare", "research", "discussed",
            "latest", "developments", "major", "important",
        }

        query_terms = {
            word
            for word in re.findall(r"[a-zA-Z0-9]{3,}", question.lower())
            if word not in stop_words
        }

        # These terms help surface substantive technical material for
        # broad enterprise-agent research questions. They are ranking
        # hints only; they are not facts and are never added to evidence.
        technical_terms = {
            "agent", "agents", "agentic", "orchestration", "multi-agent",
            "workflow", "workflows", "model", "models", "reasoning",
            "protocol", "protocols", "mcp", "api", "apis", "tool",
            "tools", "retrieval", "rag", "embedding", "embeddings",
            "multimodal", "context", "grounding", "evaluation",
            "evaluations", "benchmark", "benchmarks", "latency",
            "inference", "compute", "chips", "governance", "security",
            "guardrails", "deterministic", "autonomy", "autonomous",
            "deployment", "production", "architecture", "architectures",
            "integration", "integrations", "data", "memory",
        }

        boilerplate_patterns = (
            "share article",
            "read more",
            "sign up",
            "subscribe",
            "get it in your inbox",
            "skip to main content",
            "welcome to",
            "print share",
            "all rights reserved",
            "cookie policy",
        )

        intro_patterns = (
            "in this article",
            "this article explores",
            "below, we",
            "in this report",
            "this report provides",
            "over the last few weeks",
            "the following trends",
        )

        def split_into_windows(content: str) -> list[str]:
            """Create short, overlapping sentence windows from article text."""

            normalized = re.sub(r"\s+", " ", content).strip()
            if not normalized:
                return []

            # Sentence windows work even when HTML extraction has flattened
            # the article into one long paragraph.
            sentences = [
                sentence.strip()
                for sentence in re.split(
                    r"(?<=[.!?])\s+(?=[A-Z0-9â€œ\"'])",
                    normalized,
                )
                if len(sentence.strip()) >= 35
            ]

            if not sentences:
                return [normalized[:1600]]

            windows = []
            window_size = 3

            for index in range(0, len(sentences), 2):
                group = sentences[index:index + window_size]
                if not group:
                    continue

                window = " ".join(group).strip()
                if len(window) >= 100:
                    windows.append(window)

            # If sentence segmentation is poor, preserve the available text
            # rather than silently dropping the source.
            if not windows and len(normalized) >= 50:
                windows.append(normalized[:1600])

            return windows

        def select_relevant_passages(
            content: str,
            title: str,
            limit: int = 1600,
        ) -> str:
            """Rank substantive sentence windows and retain complete windows."""

            title_terms = {
                word
                for word in re.findall(r"[a-zA-Z0-9]{3,}", title.lower())
                if word not in stop_words
            }

            candidates = split_into_windows(content)
            scored = []

            for index, passage in enumerate(candidates):
                lower_passage = passage.lower()
                passage_terms = set(
                    re.findall(r"[a-zA-Z0-9]{3,}", lower_passage)
                )

                query_overlap = query_terms.intersection(passage_terms)
                title_overlap = title_terms.intersection(passage_terms)
                technical_overlap = technical_terms.intersection(passage_terms)

                score = (
                    len(query_overlap) * 3
                    + len(title_overlap)
                    + len(technical_overlap) * 2
                )

                # Favor substantive claims, examples, mechanisms and
                # measurable findings over navigation or introductory copy.
                if any(term in lower_passage for term in (
                    "for example", "for instance", "because",
                    "enables", "allows", "requires", "introduced",
                    "provides", "measured", "survey", "percent",
                    "%", "governance", "architecture", "protocol",
                    "evaluation", "security", "deployment",
                )):
                    score += 2

                if any(phrase in lower_passage for phrase in boilerplate_patterns):
                    score -= 12

                if any(phrase in lower_passage for phrase in intro_patterns):
                    score -= 3

                # Avoid selecting windows that only repeat the headline
                # without containing query or technical evidence.
                if not query_overlap and not technical_overlap:
                    score -= 2

                scored.append({
                    "index": index,
                    "score": score,
                    "text": passage,
                })

            # Select high-scoring windows, avoiding adjacent duplicates.
            ranked = sorted(
                scored,
                key=lambda item: (item["score"], -item["index"]),
                reverse=True,
            )

            selected = []
            selected_indices = set()

            for item in ranked:
                if item["score"] <= 0:
                    continue

                if any(
                    abs(item["index"] - chosen) <= 1
                    for chosen in selected_indices
                ):
                    continue

                selected.append(item)
                selected_indices.add(item["index"])

                if len(selected) >= 5:
                    break

            # Keep the article's original order in the prompt.
            selected.sort(key=lambda item: item["index"])

            passages = []
            total_length = 0

            for item in selected:
                passage = item["text"].strip()

                # Never cut a selected passage in the middle. If the next
                # complete passage does not fit, leave it out.
                required = len(passage) + (2 if passages else 0)
                if total_length + required > limit:
                    continue

                passages.append(passage)
                total_length += required

            # Fallback: keep a short, complete sentence window if no
            # candidate matched the lexical scoring terms.
            if not passages and candidates:
                fallback = candidates[0].strip()
                if len(fallback) <= limit:
                    passages.append(fallback)
                else:
                    shortened = fallback[:limit]
                    last_boundary = max(
                        shortened.rfind(". "),
                        shortened.rfind("? "),
                        shortened.rfind("! "),
                    )
                    if last_boundary > 100:
                        passages.append(shortened[:last_boundary + 1])

            return "\n\n".join(passages)
                # Rank the complete candidate pool from every web-search call.
        # Successfully extracted pages are prioritized by the shared
        # ranking function used by source_extractor.py.
        ranked_results = rank_web_sources(
            question=question,
            results=web_results,
            limit=5,
        )

        unique_results = []

        for result in ranked_results:
            title = result.get("title", "")
            url = (result.get("url") or "").strip()
            content = (result.get("content") or "").strip()
            snippet = (result.get("snippet") or "").strip()
            extraction_status = result.get(
                "extraction_status", "failed"
            )

            if len(content) >= 50 and extraction_status == "success":
                evidence_content = select_relevant_passages(
                    content=content,
                    title=title,
                )
                evidence_type = "ranked_extracted_passages"
            else:
                evidence_content = snippet[:800]
                evidence_type = "search_snippet"

            if not evidence_content:
                continue

            unique_results.append({
                "title": title,
                "url": url,
                "published_date": result.get("published_date"),
                "evidence_type": evidence_type,
                "content": evidence_content,
            })

        if not unique_results:
            return (
                "I couldn't retrieve sufficient readable "
                "information from the web search results."
            )

        evidence = [
            {
                "source_number": index,
                **result,
            }
            for index, result in enumerate(unique_results, start=1)
        ]

        # Temporary diagnostics: inspect the exact passages sent to the LLM.
        print("\n========== SELECTED WEB EVIDENCE ==========")
        for item in evidence:
            print(
                f"Source [{item['source_number']}]",
                "| Title:", item.get("title"),
                "| Evidence type:", item.get("evidence_type"),
                "| Characters:", len(item.get("content") or ""),
                "| URL:", item.get("url"),
            )
            print("Selected passages:")
            print(item.get("content", ""))
            print("-------------------------------------------")
        print("===========================================\n")

        prompt = f"""
CONVERSATION HISTORY:
{json.dumps((conversation_history or [])[-10:], ensure_ascii=False)}

USER QUESTION:
{question}

RETRIEVED WEB RESEARCH EVIDENCE:
{json.dumps(evidence, ensure_ascii=False, indent=2)}

TASK:
Write an evidence-qualified research answer using only the supplied evidence.

CLASSIFY THE EVIDENCE BEFORE WRITING:

A. REPORTED OBSERVATION:
A source describes something already observed, deployed, measured,
or reported. Attribute it to that source. Do not imply universal
industry adoption.

B. REPORTED FINDING / STATISTIC:
A source reports a survey, dataset, percentage, count, or comparison.
Preserve the population, timeframe, attribution, and qualifications.
Do not present it as independently verified or universally representative.

C. VENDOR CLAIM:
A company describes its own product, capability, certification,
benchmark, or announcement. Explicitly attribute it to that company.
Never generalize it to the whole industry.

D. PREDICTION / EXPECTATION:
A source says something will, may, could, or is expected to happen.
Keep it in future-oriented language and identify it as a prediction.

E. ANALYST INTERPRETATION:
A source offers an opinion, recommendation, or interpretation.
Attribute it as a perspective, not an established fact.

STRICT EVIDENCE AND CITATION RULES:

1. Use only facts directly supported by supplied evidence.
2. Prefer successfully extracted webpage passages over search snippets.
3. A search snippet is limited evidence, not a full article.
4. Never invent statistics, dates, announcements, technical details,
   company statements, sources, or forecasts.
5. Attribute each claim to the source that actually supports it.
6. Cite factual claims using the exact source_number.
7. Never guess or invent source numbers.
8. Preserve qualifications such as "nearly", "more than", "may",
   "plans to", and stated populations or timeframes.
9. A survey or publisher dataset is a reported finding, not proof
   of causation or universal adoption.
10. Distinguish what has happened from what is expected to happen.
11. Do not describe a trend as universal, dominant, or the default
    architecture unless the evidence establishes that scope.
12. Do not turn a vendor announcement into an industry-wide trend.
13. Compare publishers only where their evidence supports comparison.
14. If sources disagree or evidence is incomplete, say so.
15. Do not use general knowledge to fill factual gaps.
16. Avoid repeating the same finding under multiple headings.

ANSWER STRUCTURE:
- Begin with a concise overview without overstating the evidence.
- Organize findings into relevant themes.
- Explain technical developments only when supported.
- Identify whether claims are reported, measured, vendor-stated,
  or predicted.
- Keep predictions separate from observed developments.
- Compare publishers' perspectives where supported.
- End with material evidence limitations.

Return ONLY valid JSON:

{{
    "answer": "Your evidence-based research answer with accurate citations."
}}
""".strip()

        system_prompt = """
You are a careful enterprise technology research analyst.

Classify evidence as a reported observation, reported statistic,
vendor claim, prediction, or analyst interpretation.

Use wording that communicates the evidence status accurately.

A publisher's statistic is not independently verified merely because
it appears in the supplied evidence.

A prediction must never be written as an outcome that has already
happened.

A vendor claim must remain attributed to that vendor.

Do not claim universal adoption from a single source.

Associate every factual claim with the exact supporting source number.
Never fabricate citations, statistics, source details, or technical claims.

If evidence is incomplete, state the limitation clearly.

Return valid JSON with one string field named answer.
""".strip()

        try:
            raw_response = generate_response(
                prompt=prompt,
                system_prompt=system_prompt,
            )

            result = self._parse_json_response(raw_response)
            answer = result.get("answer")

            if not isinstance(answer, str) or not answer.strip():
                raise ValueError("Invalid grounded answer.")

            return answer.strip()

        except (ValueError, AttributeError):
            return (
                "I couldn't generate a reliable answer from "
                "the retrieved web research evidence."
            )


    def _build_system_prompt(self) -> str:
        """Build the agent's tool-selection system prompt."""

        tools = self.registry.list_tools()

        tool_description = json.dumps(
            tools,
            indent=2,
            ensure_ascii=False,
        )

        return f"""
You are an intelligent enterprise AI assistant.

You can use tools to answer user questions.

AVAILABLE TOOLS AND THEIR PARAMETERS:
{tool_description}

MANDATORY TOOL ARGUMENT RULES:

1. Every tool call MUST include all parameters marked as required.
2. company_search requires a non-empty string parameter named "query".
3. web_search requires a non-empty string parameter named "query".
4. Optional parameters may be omitted when their defaults are appropriate.
5. Never return an empty arguments object for a tool that requires parameters.
6. Never invent parameter names.
7. The query must describe the user's actual information need.
8. If a tool call fails because arguments are invalid, correct the arguments before retrying.

DECISION RULES:

1. Use company_search when the user asks about uploaded documents,
   company information, or the enterprise knowledge base.

2. Use web_search when current external information or web research
   is required.

3. Use multiple tools when the user explicitly needs both internal
   document information and external research.

4. Do not use web search as a substitute for company document retrieval.

5. Do not claim to have searched documents unless company_search
   actually executed successfully.

6. Do not invent tool results or claim a failed tool succeeded.

7. After receiving tool results, evaluate whether additional tools
   are necessary.

8. If company_search returns no matching results, clearly explain
   that no relevant information was found in the uploaded documents.

OUTPUT FORMAT:

When a tool is needed, return ONLY JSON.

Example company document search:

{{
    "action": "tool",
    "tool_name": "company_search",
    "arguments": {{
        "query": "programming fundamentals required before learning machine learning",
        "top_k": 5,
        "similarity_threshold": 0.55
    }},
    "reason": "Search uploaded company documents for the requested information."
}}

Example web search:

{{
    "action": "tool",
    "tool_name": "web_search",
    "arguments": {{
        "query": "latest artificial intelligence developments",
        "max_results": 5
    }},
    "reason": "Research current external information."
}}

When you can answer directly, return ONLY JSON:

{{
    "action": "final",
    "answer": "Your answer"
}}

Do not return Markdown around JSON.
""".strip()


    def _parse_decision(self, response: str) -> dict:
        """Validate the agent's tool or final-answer decision."""

        decision = self._parse_json_response(response)

        action = decision.get("action")

        if action == "final":
            if not isinstance(decision.get("answer"), str):
                raise ValueError("Final answer must be a string.")

        elif action == "tool":
            if not isinstance(decision.get("tool_name"), str):
                raise ValueError("Tool name must be a string.")

            if not isinstance(decision.get("arguments", {}), dict):
                raise ValueError(
                    "Tool arguments must be a JSON object."
                )

        else:
            raise ValueError("Invalid AI action.")

        return decision

    def _generate_final_answer(
        self,
        question: str,
        tool_results: list[dict],
        conversation_history: list[dict],
        fallback_answer: str = "",
    ) -> str:
        """Choose the appropriate final-answer strategy."""

        has_web_results = any(
            item.get("tool") == "web_search"
            and isinstance(item.get("result"), list)
            and len(item["result"]) > 0
            for item in tool_results
        )

        has_company_results = any(
            item.get("tool") == "company_search"
            and isinstance(item.get("result"), list)
            and len(item["result"]) > 0
            for item in tool_results
        )

        # Preserve the existing web-grounded research workflow.
        if has_web_results:
            return self.generate_web_grounded_answer(
                question=question,
                tool_results=tool_results,
                conversation_history=conversation_history,
            )

        # Generate answers directly from retrieved company documents.
        if has_company_results:
            return self.generate_company_answer(
                question=question,
                tool_results=tool_results,
                conversation_history=conversation_history,
            )

        # Preserve the planning model's answer when no search
        # results are available.
        if fallback_answer:
            return fallback_answer

        final_prompt = f"""
    USER QUESTION:
    {question}

    CONVERSATION HISTORY:
    {json.dumps(conversation_history[-10:], ensure_ascii=False)}

    TOOL RESULTS:
    {json.dumps(tool_results, ensure_ascii=False)}

    Answer using only information supported by the tool results.
    If information is missing, explain the limitation.

    Return ONLY valid JSON:
    {{"answer": "Your answer"}}
    """.strip()

        try:
            raw_response = generate_response(
                prompt=final_prompt,
                system_prompt=(
                    "You are an enterprise AI assistant. "
                    "Never invent facts or claim a tool succeeded "
                    "when its result does not support that claim. "
                    "Return valid JSON with an answer field."
                ),
            )

            result = self._parse_json_response(raw_response)
            answer = result.get("answer")

            if not isinstance(answer, str) or not answer.strip():
                raise ValueError("Invalid final answer.")

            return answer.strip()

        except (ValueError, AttributeError):
            return (
                "I couldn't generate a reliable answer "
                "from the available information."
            )


    def run(
        self,
        question: str,
        conversation_history: list[dict] | None = None,
    ) -> dict:
        """Run the agent's tool-selection and answer-generation loop."""

        if not question or not question.strip():
            raise ValueError("Question cannot be empty.")

        history = conversation_history or []
        tool_results = []
        used_tools = []

        system_prompt = self._build_system_prompt()

        for _ in range(self.max_tool_calls):

            # Build compact results for the planning LLM.
            # Full webpage content stays in tool_results.
            planning_results = []

            for item in tool_results:
                result_list = item.get("result", [])

                if not isinstance(result_list, list):
                    continue

                compact_results = []

                for result in result_list:
                    if not isinstance(result, dict):
                        continue

                    if item.get("tool") == "web_search":
                        compact_results.append({
                            "title": result.get("title", ""),
                            "url": result.get("url", ""),
                            "snippet": (
                                result.get("snippet") or ""
                            )[:500],
                            "extraction_status": result.get(
                                "extraction_status",
                                "failed",
                            ),
                            "published_date": result.get(
                                "published_date"
                            ),
                        })

                    elif item.get("tool") == "company_search":
                        compact_results.append({
                            "document_name": result.get(
                                "document_name", ""
                            ),
                            "content": (
                                result.get("content") or ""
                            )[:500],
                            "similarity": result.get("similarity"),
                        })

                planning_results.append({
                    "tool": item.get("tool"),
                    "reason": item.get("reason", ""),
                    "result": compact_results,
                })

            prompt = f"""
CONVERSATION HISTORY:
{json.dumps(history[-10:], ensure_ascii=False)}

USER QUESTION:
{question}

PREVIOUS TOOL RESULTS:
{json.dumps(planning_results, ensure_ascii=False)}

Decide whether to use another tool or provide the final answer.
""".strip()

            raw_response = generate_response(
                prompt=prompt,
                system_prompt=system_prompt,
            )

            try:
                decision = self._parse_decision(raw_response)

                print("\n========== AGENT DEBUG ==========")
                print("Selected action:", decision.get("action"))
                print("Selected tool:", decision.get("tool_name"))
                print("Reason:", decision.get("reason"))
                print("================================\n")

            except ValueError:
                retry_prompt = f"""
Your previous response was not valid JSON.

Return exactly one valid JSON object using the required format.
Do not include Markdown or explanations.

USER QUESTION:
{question}

AVAILABLE TOOLS:
{json.dumps(self.registry.list_tools(), ensure_ascii=False)}

PREVIOUS TOOL RESULTS:
{json.dumps(planning_results, ensure_ascii=False)}
""".strip()

                retry_response = generate_response(
                    prompt=retry_prompt,
                    system_prompt=system_prompt,
                )

                decision = self._parse_decision(retry_response)

            if decision["action"] == "final":

                final_answer = self._generate_final_answer(
                    question=question,
                    tool_results=tool_results,
                    conversation_history=history,
                    fallback_answer=decision["answer"],
                )

                sources = extract_sources(
                    tool_results,
                    question=question,
                )

                return {
                    "answer": final_answer,
                    "tool_results": tool_results,
                    "used_tools": used_tools,
                    "company_sources": sources["company_sources"],
                    "web_sources": sources["web_sources"],
                }

            tool_name = decision.get("tool_name")
            arguments = decision.get("arguments", {})

            try:
                result = self.registry.execute(
                    tool_name,
                    arguments,
                )

                print("\n========== TOOL DEBUG ==========")
                print("Tool executed:", tool_name)
                print("Arguments:", arguments)

                if isinstance(result, list):
                    print("Results returned:", len(result))

                    # Diagnostic information for every web result.
                    if tool_name == "web_search":
                        for index, item in enumerate(
                            result,
                            start=1,
                        ):
                            if isinstance(item, dict):
                                print(
                                    f"Source {index}:",
                                    "Title:", item.get("title"),
                                    "| Extraction:",
                                    item.get("extraction_status"),
                                    "| Content length:",
                                    len(item.get("content") or ""),
                                    "| URL:", item.get("url"),
                                )
                else:
                    print("Tool result:", result)

                print("================================\n")

                used_tools.append({
                    "tool": tool_name,
                    "arguments": arguments,
                    "status": "success",
                })

            except Exception as error:
                result = {
                    "error": str(error),
                    "status": "failed",
                }

                used_tools.append({
                    "tool": tool_name,
                    "arguments": arguments,
                    "status": "failed",
                })

                print("TOOL EXECUTION ERROR:", str(error))

            tool_results.append({
                "tool": tool_name,
                "reason": decision.get("reason", ""),
                "result": result,
            })

        final_answer = self._generate_final_answer(
            question=question,
            tool_results=tool_results,
            conversation_history=history,
        )

        sources = extract_sources(
            tool_results,
            question=question,
        )

        return {
            "answer": final_answer,
            "tool_results": tool_results,
            "used_tools": used_tools,
            "company_sources": sources["company_sources"],
            "web_sources": sources["web_sources"],
        }
