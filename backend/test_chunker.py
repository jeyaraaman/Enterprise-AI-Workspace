from app.services.text_chunker import chunk_text


text = """
Machine Learning is a branch of Artificial Intelligence.

Machine Learning allows computers to learn patterns
from data without being explicitly programmed.

Deep Learning is a subset of Machine Learning.
"""


chunks = chunk_text(
    text,
    chunk_size=100,
    chunk_overlap=20,
)


for index, chunk in enumerate(chunks, start=1):

    print(f"\n--- Chunk {index} ---")

    print(chunk)