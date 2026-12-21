
from sentence_transformers import SentenceTransformer


MODEL_NAME = "BAAI/bge-m3"
EMBEDDING_DIMENSION = 1024
DEVICE = "cpu"
BATCH_SIZE = 8

# Load BGE-M3 on the CPU so it does not compete with Ollama
# for GPU memory.
model = SentenceTransformer(
    MODEL_NAME,
    device=DEVICE,
)


def generate_embedding(text: str) -> list[float]:
    """
    Generate a normalized 1024-dimensional BGE-M3 embedding
    for a single text using the CPU.
    """
    if not text or not text.strip():
        raise ValueError("Text cannot be empty.")

    embedding = model.encode(
        text,
        normalize_embeddings=True,
        convert_to_numpy=True,
    )

    result = embedding.tolist()

    if len(result) != EMBEDDING_DIMENSION:
        raise RuntimeError(
            f"Expected {EMBEDDING_DIMENSION} dimensions, "
            f"but received {len(result)}."
        )

    return result


def generate_embeddings(texts: list[str]) -> list[list[float]]:
    """
    Generate normalized 1024-dimensional BGE-M3 embeddings
    for multiple texts using the CPU.
    """
    if not texts:
        return []

    if any(not text or not text.strip() for text in texts):
        raise ValueError("Texts cannot contain empty values.")

    embeddings = model.encode(
        texts,
        normalize_embeddings=True,
        batch_size=BATCH_SIZE,
        show_progress_bar=True,
        convert_to_numpy=True,
    )

    results = embeddings.tolist()

    if any(
        len(embedding) != EMBEDDING_DIMENSION
        for embedding in results
    ):
        raise RuntimeError(
            "One or more embeddings have an unexpected dimension."
        )

    return results