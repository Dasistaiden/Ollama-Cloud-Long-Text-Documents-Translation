from pathlib import Path
from typing import List
import pypdf

def load_txt(path: str) -> str:
    p = Path(path)
    return p.read_text(encoding="utf-8")

def load_pdf(path: str, max_pages: int | None = None, skip_first_pages: int = 0) -> str:
    reader = pypdf.PdfReader(str(path))
    pages = []
    for i, page in enumerate(reader.pages):
        if i < skip_first_pages:
            continue
        if max_pages is not None and i >= skip_first_pages + max_pages:
            break
        pages.append(page.extract_text() or "")
    return "\n\n".join(pages)


def load_document_any(path: str,
                      skip_first_pages: int = 0,
                      max_pages: int | None = None) -> str:
    p = Path(path)
    if p.suffix.lower() == ".pdf":
        return load_pdf(str(p), max_pages=max_pages, skip_first_pages=skip_first_pages)
    else:
        return load_txt(str(p))


def paragraph_chunk_with_overlap(
    text: str,
    max_paragraphs: int = 5,   # 每個 chunk 最多幾個段落
    overlap_paragraphs: int = 2  # 與上一個 chunk 重疊的段落數（1–2 比較常見）
) -> List[str]:
    """
    1. 以原文段落為單位切 chunk，避免段落被切斷。
    2. 每個新 chunk 開頭，附上上一個 chunk 的最後 overlap_paragraphs 個段落作為 overlap。
    """
    paragraphs = [p.strip() for p in text.split("\n\n") if p.strip()]
    chunks: List[str] = []

    if not paragraphs:
        return chunks

    i = 0
    n = len(paragraphs)

    while i < n:
        # 這次 chunk 的「實際新段落」範圍
        start = i
        end = min(i + max_paragraphs, n)
        current_chunk_paras = paragraphs[start:end]

        # 如果不是第一個 chunk，就加上上一個 chunk 的最後 overlap 段落
        if chunks and overlap_paragraphs > 0:
            # 從上一個 chunk 解回段落（假設也用 "\n\n" join）
            prev_chunk_paras = chunks[-1].split("\n\n")
            overlap = prev_chunk_paras[-overlap_paragraphs:]
            # 避免重複同一段（已經在 overlap 裡的段落不要再加一次）
            current_chunk_paras = overlap + current_chunk_paras

        chunk_text = "\n\n".join(current_chunk_paras)
        chunks.append(chunk_text)

        # 下一輪往後推：只往前推「非 overlap 的那幾段」
        i += max_paragraphs

    return chunks