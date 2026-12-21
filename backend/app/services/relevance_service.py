import re


NO_COMPANY_ANSWER = (
    "I couldn't find the answer in the provided company documents."
)


STOP_WORDS = {
    "what",
    "is",
    "are",
    "the",
    "a",
    "an",
    "of",
    "to",
    "for",
    "in",
    "on",
    "and",
    "or",
    "why",
    "how",
    "when",
    "where",
    "which",
    "who",
    "does",
    "do",
    "can",
    "could",
    "would",
    "should",
    "explain",
    "tell",
    "me",
    "about",
    "difference",
    "between",
}


def normalize_text(text: str) -> str:
    text = text.lower()

    text = re.sub(
        r"[^a-z0-9\s\-]",
        " ",
        text,
    )

    text = re.sub(
        r"\s+",
        " ",
        text,
    )

    return text.strip()


def tokenize(text: str) -> set[str]:
    normalized = normalize_text(text)

    words = normalized.split()

    return {
        word
        for word in words
        if word not in STOP_WORDS
        and len(word) > 1
    }


def phrase_in_text(
    phrase: str,
    text: str,
) -> bool:
    phrase_normalized = normalize_text(phrase)
    text_normalized = normalize_text(text)

    return phrase_normalized in text_normalized


def question_subject_tokens(question: str) -> set[str]:
    return tokenize(question)


def content_tokens(content: str) -> set[str]:
    return tokenize(content)


def calculate_keyword_overlap(
    question: str,
    content: str,
) -> float:

    question_tokens = question_subject_tokens(question)

    if not question_tokens:
        return 0.0

    content_words = content_tokens(content)

    matched = question_tokens.intersection(content_words)

    return len(matched) / len(question_tokens)


def has_strong_subject_match(
    question: str,
    content: str,
) -> bool:

    normalized_question = normalize_text(question)
    normalized_content = normalize_text(content)

    # ---------------------------------------------
    # Explicit multi-word concepts
    # ---------------------------------------------

    important_phrases = [
        "machine learning",
        "supervised learning",
        "unsupervised learning",
        "reinforcement learning",
        "deep learning",
        "k nearest neighbors",
        "k-nearest neighbors",
        "support vector machines",
        "gradient boosting machines",
        "decision trees",
        "random forest",
        "linear regression",
        "polynomial regression",
        "convolutional neural network",
        "recurrent neural network",
        "natural language processing",
    ]

    concept_aliases = {
        "k nearest neighbors": [
            "k nearest neighbors",
            "k-nearest neighbors",
            "knn",
        ],
        "k-nearest neighbors": [
            "k nearest neighbors",
            "k-nearest neighbors",
            "knn",
        ],
        "support vector machines": [
            "support vector machines",
            "support vector machine",
            "svm",
        ],
        "random forest": [
            "random forest",
            "random forests",
        ],
        "convolutional neural network": [
            "convolutional neural network",
            "convolutional neural networks",
            "cnn",
        ],
        "recurrent neural network": [
            "recurrent neural network",
            "recurrent neural networks",
            "rnn",
        ],
    }

    for phrase in important_phrases:

        if phrase not in normalized_question:
            continue

        aliases = concept_aliases.get(
            phrase,
            [phrase],
        )

        if any(
            alias in normalized_content
            for alias in aliases
        ):
            return True

    # ---------------------------------------------
    # General token matching
    # ---------------------------------------------

    question_tokens = question_subject_tokens(question)
    content_words = content_tokens(content)

    if not question_tokens:
        return False

    matched = question_tokens.intersection(
        content_words
    )

    return len(matched) >= max(
        1,
        min(2, len(question_tokens)),
    )


def looks_like_definition_question(
    question: str,
) -> bool:

    normalized = normalize_text(question)

    definition_patterns = [
        r"^what is ",
        r"^what are ",
        r"^what does ",
        r"^define ",
        r"^explain ",
        r"^tell me about ",
    ]

    return any(
        re.search(pattern, normalized)
        for pattern in definition_patterns
    )


def looks_like_why_question(
    question: str,
) -> bool:

    normalized = normalize_text(question)

    return (
        normalized.startswith("why ")
        or " why " in normalized
    )


def looks_like_list_question(
    question: str,
) -> bool:

    normalized = normalize_text(question)

    list_phrases = [
        "what algorithms",
        "what are the algorithms",
        "which algorithms",
        "list the algorithms",
        "what techniques",
        "which techniques",
        "what methods",
        "which methods",
        "list",
        "under supervised learning",
        "under unsupervised learning",
    ]

    return any(
        phrase in normalized
        for phrase in list_phrases
    )


def content_has_definition_signal(
    question: str,
    content: str,
) -> bool:

    normalized_question = normalize_text(question)
    normalized_content = normalize_text(content)

    # ---------------------------------------------
    # Identify the requested subject
    # ---------------------------------------------

    subject = normalized_question

    prefixes = [
        "what is ",
        "what are ",
        "what does ",
        "define ",
        "explain ",
        "tell me about ",
    ]

    for prefix in prefixes:
        if subject.startswith(prefix):
            subject = subject[len(prefix):]
            break

    subject = subject.strip(" ?")

    if not subject:
        return False

    # ---------------------------------------------
    # Look for actual explanatory language
    # ---------------------------------------------

    definition_signals = [
        "is a ",
        "is an ",
        "is the ",
        "are ",
        "refers to",
        "defined as",
        "means ",
        "is used to",
        "used for",
        "works by",
        "allows ",
        "enables ",
        "learns ",
        "algorithm",
        "technique",
        "method",
        "process",
    ]

    # ---------------------------------------------
    # Subject aliases
    # ---------------------------------------------

    subject_aliases = {
        "k nearest neighbors": [
            "k nearest neighbors",
            "k-nearest neighbors",
            "knn",
        ],
        "k-nearest neighbors": [
            "k nearest neighbors",
            "k-nearest neighbors",
            "knn",
        ],
        "support vector machines": [
            "support vector machines",
            "support vector machine",
            "svm",
        ],
        "random forest": [
            "random forest",
            "random forests",
        ],
        "convolutional neural network": [
            "convolutional neural network",
            "convolutional neural networks",
            "cnn",
        ],
        "recurrent neural network": [
            "recurrent neural network",
            "recurrent neural networks",
            "rnn",
        ],
    }

    aliases = subject_aliases.get(
        subject,
        [subject],
    )

    if not any(
        alias in normalized_content
        for alias in aliases
    ):
        return False

    # ---------------------------------------------
    # Check for explanatory language
    # ---------------------------------------------

    for signal in definition_signals:
        if signal in normalized_content:
            return True

    return False


def content_supports_why_question(
    content: str,
) -> bool:

    normalized = normalize_text(content)

    why_signals = [
        "important because",
        "important for",
        "importance",
        "benefit",
        "benefits",
        "advantage",
        "advantages",
        "helps ",
        "allows ",
        "enables ",
        "useful",
        "why is it important",
    ]

    return any(
        signal in normalized
        for signal in why_signals
    )


def content_supports_list_question(
    question: str,
    content: str,
) -> bool:

    normalized_question = normalize_text(question)
    normalized_content = normalize_text(content)

    # ---------------------------------------------
    # Supervised learning
    # ---------------------------------------------

    if "under supervised learning" in normalized_question:

        required_signals = [
            "supervised learning",
            "classification",
            "regression",
        ]

        matches = sum(
            signal in normalized_content
            for signal in required_signals
        )

        return matches >= 2

    # ---------------------------------------------
    # Unsupervised learning
    # ---------------------------------------------

    if "under unsupervised learning" in normalized_question:

        required_signals = [
            "unsupervised learning",
            "clustering",
            "dimensionality reduction",
        ]

        matches = sum(
            signal in normalized_content
            for signal in required_signals
        )

        return matches >= 2

    # ---------------------------------------------
    # Generic list question
    # ---------------------------------------------

    return has_strong_subject_match(
        question,
        content,
    )


def is_company_relevant(
    question: str,
    company_results: list[dict],
    minimum_similarity: float = 0.55,
) -> bool:

    if not question or not question.strip():
        return False

    if not company_results:
        return False

    # ---------------------------------------------
    # Sort by similarity
    # ---------------------------------------------

    ranked_results = sorted(
        company_results,
        key=lambda result: result.get(
            "similarity",
            0.0,
        ),
        reverse=True,
    )

    # ---------------------------------------------
    # Examine strongest few chunks
    # ---------------------------------------------

    for result in ranked_results[:5]:

        similarity = float(
            result.get(
                "similarity",
                0.0,
            )
        )

        content = result.get(
            "content",
            "",
        )

        if not content:
            continue

        # -----------------------------------------
        # Strong explicit concept match
        #
        # Technical concepts can sometimes have
        # lower embedding similarity because the
        # company document is a roadmap/list.
        #
        # Example:
        # "What is K-Nearest Neighbors?"
        #
        # similarity = 0.531
        # content = "K-Nearest Neighbors (KNN)"
        #
        # This should still be recognized as a
        # company-related concept.
        # -----------------------------------------

        strong_subject_match = has_strong_subject_match(
            question,
            content,
        )

        if not strong_subject_match:
            continue

        # -----------------------------------------
        # Explicit technical concept threshold
        # -----------------------------------------

        if similarity >= 0.50:

            # -------------------------------------
            # Definition questions
            # -------------------------------------

            if looks_like_definition_question(question):

                if content_has_definition_signal(
                    question,
                    content,
                ):
                    return True

                # ---------------------------------
                # The company document may only
                # mention the concept in a roadmap.
                #
                # We still consider it company
                # relevant because the exact concept
                # exists in the company document.
                #
                # The answer-generation layer must
                # decide whether the document
                # actually contains enough information
                # to answer the question.
                # ---------------------------------

                return True

            # -------------------------------------
            # Why questions
            # -------------------------------------

            if looks_like_why_question(question):

                if content_supports_why_question(
                    content,
                ):
                    return True

                continue

            # -------------------------------------
            # List questions
            # -------------------------------------

            if looks_like_list_question(question):

                if content_supports_list_question(
                    question,
                    content,
                ):
                    return True

                continue

            # -------------------------------------
            # General factual questions
            # -------------------------------------

            keyword_overlap = calculate_keyword_overlap(
                question,
                content,
            )

            if keyword_overlap >= 0.50:
                return True

        # -----------------------------------------
        # Normal similarity threshold
        # -----------------------------------------

        elif similarity >= minimum_similarity:

            keyword_overlap = calculate_keyword_overlap(
                question,
                content,
            )

            if keyword_overlap >= 0.50:
                return True

    return False