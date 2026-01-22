from pathlib import Path
from typing import List
import pypdf


def load_pdf(path: str | Path, skip_first_pages: int = 0, max_pages: int | None = None) -> List[str]:
    """Load PDF as list of page texts (each page = one chunk). Returns list for page-chunking."""
    reader = pypdf.PdfReader(str(path))
    pages = []
    page_count = len(reader.pages)
    
    for i, page in enumerate(reader.pages):
        if i < skip_first_pages:
            continue
        if max_pages is not None and (i - skip_first_pages) >= max_pages:
            break
        page_text = page.extract_text() or ""
        pages.append(page_text.strip())
    
    print(f"Loaded {len(pages)} pages (skipped {skip_first_pages}, total available: {page_count})")
    return pages  # Returns list[str], one chunk per page


def load_pdf_text(path: str | Path, skip_first_pages: int = 0, max_pages: int | None = None) -> str:
    """Backward compatible: Load PDF as single concatenated text."""
    pages = load_pdf(path, skip_first_pages, max_pages)
    return "\n\n--- Page Break ---\n\n".join(pages)


def paragraph_chunk_with_overlap(
    text: str,
    max_paragraphs: int,       
    overlap_paragraphs: int    
) -> List[str]:
    """
    Paragraph-level chunking with overlap. Optimized to work with paragraph list directly.
    """
    paragraphs = [p.strip() for p in text.split("\n\n") if p.strip()]
    chunks: List[str] = []

    if not paragraphs:
        return chunks

    i = 0
    n = len(paragraphs)

    while i < n:
        end = min(i + max_paragraphs, n)
        current_chunk_paras = paragraphs[i:end]

        # Add overlap from previous chunk (work with paragraph list, not joined text)
        if chunks and overlap_paragraphs > 0 and i > 0:
            overlap_start = max(0, i - overlap_paragraphs)
            overlap = paragraphs[overlap_start:i]
            current_chunk_paras = overlap + current_chunk_paras

        chunk_text = "\n\n".join(current_chunk_paras)
        chunks.append(chunk_text)

        i += max_paragraphs

    return chunks


