from app.db.session import SessionLocal
from app.services.semantic_search import semantic_search
from app.services.relevance_service import is_company_relevant


db = SessionLocal()

questions = [
    "What is K-Nearest Neighbors?",
    "What is machine learning?",
    "Why is machine learning important?",
    "What algorithms are listed under supervised learning?",
    "What is the capital of France?",
]


try:
    for question in questions:

        results = semantic_search(
            db=db,
            user_id=3,
            query=question,
            top_k=10,
            similarity_threshold=0.0,
        )

        relevant = is_company_relevant(
            question,
            results,
        )

        print(f"{question} => {relevant}")

finally:
    db.close()