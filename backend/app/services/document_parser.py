from pathlib import Path
import re

from pypdf import PdfReader
from docx import Document as DocxDocument


def extract_text(file_path: str) -> str:
    path = Path(file_path)
    extension = path.suffix.lower()

    if extension == ".pdf":
        return extract_pdf_text(file_path)

    if extension == ".txt":
        return extract_txt_text(file_path)

    if extension == ".docx":
        return extract_docx_text(file_path)

    raise ValueError(f"Unsupported file type: {extension}")


def clean_extracted_text(text: str) -> str:
    if not text:
        return ""

    # Normalize line endings
    text = text.replace("\r\n", "\n").replace("\r", "\n")

    # Remove excessive whitespace
    text = re.sub(r"[ \t]+", " ", text)

    # Remove excessive blank lines
    text = re.sub(r"\n{3,}", "\n\n", text)

    # Fix common extraction artifacts from roadmap PDFs
    replacements = {
        "Data CollectionData Sources": "Data Collection\nData Sources",
        "Types of Machine LearningUnsupervised Learning": (
            "Types of Machine Learning\nUnsupervised Learning"
        ),
        "ClusteringDimensionality Reduction": (
            "Clustering\nDimensionality Reduction"
        ),
        "Convolutional Neural NetworkPooling": (
            "Convolutional Neural Network\nPooling"
        ),
        "RNN GRU LSMT": "RNN\nGRU\nLSTM",
        "PyTorchScikit-learn": "PyTorch\nScikit-learn",
        "RecallF1-Score": "Recall\nF1-Score",
        "Precision Recall": "Precision\nRecall",
        "Linear AlgebraCalculus": "Linear Algebra\nCalculus",
    }

    for old, new in replacements.items():
        text = text.replace(old, new)

    return text.strip()


def extract_pdf_text(file_path: str) -> str:
    reader = PdfReader(file_path)

    pages = []

    for page in reader.pages:
        page_text = page.extract_text()

        if page_text:
            pages.append(page_text)

    text = "\n\n".join(pages)

    return clean_extracted_text(text)


def extract_txt_text(file_path: str) -> str:
    with open(
        file_path,
        "r",
        encoding="utf-8",
        errors="ignore",
    ) as file:
        text = file.read()

    return clean_extracted_text(text)


def extract_docx_text(file_path: str) -> str:
    document = DocxDocument(file_path)

    paragraphs = []

    for paragraph in document.paragraphs:
        if paragraph.text.strip():
            paragraphs.append(paragraph.text.strip())

    text = "\n".join(paragraphs)

    return clean_extracted_text(text)