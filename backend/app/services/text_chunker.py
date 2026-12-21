import re


def _clean_chunk_text(text: str) -> str:
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)

    return text.strip()


def chunk_text(
    text: str,
    chunk_size: int = 1000,
    chunk_overlap: int = 200,
) -> list[str]:

    if not text:
        return []

    if chunk_overlap >= chunk_size:
        raise ValueError(
            "chunk_overlap must be smaller than chunk_size"
        )

    # Normalize text while preserving meaningful line breaks.
    text = text.replace("\r\n", "\n").replace("\r", "\n")

    # Clean spaces but preserve paragraphs/lines.
    lines = []

    for line in text.split("\n"):
        line = re.sub(r"[ \t]+", " ", line).strip()

        if line:
            lines.append(line)

    text = "\n".join(lines)

    if not text:
        return []

    chunks = []

    start = 0
    text_length = len(text)

    while start < text_length:

        end = min(
            start + chunk_size,
            text_length,
        )

        # Prefer ending at a paragraph/line boundary.
        if end < text_length:

            newline_position = text.rfind(
                "\n",
                start,
                end,
            )

            if newline_position > start:
                end = newline_position

            else:
                space_position = text.rfind(
                    " ",
                    start,
                    end,
                )

                if space_position > start:
                    end = space_position

        chunk = _clean_chunk_text(
            text[start:end]
        )

        if chunk:
            chunks.append(chunk)

        if end >= text_length:
            break

        # Create overlap.
        next_start = max(
            0,
            end - chunk_overlap,
        )

        # Move forward to a clean line boundary.
        next_newline = text.find(
            "\n",
            next_start,
            end,
        )

        if next_newline != -1:
            next_start = next_newline + 1

        start = next_start

    return chunks