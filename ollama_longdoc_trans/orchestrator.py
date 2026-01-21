from pathlib import Path
from . import utils, ingest, translate
from tqdm import tqdm


def run_pipeline(input_path: str, src_lang: str, tgt_lang: str, config_path: str = "config.yaml"):
    config = utils.load_config(config_path)

    # 讀 ingest 區塊的設定
    ingest_cfg = config.get("ingest", {})
    skip_first = ingest_cfg.get("skip_first_pages", 0)
    max_pages = ingest_cfg.get("max_pages", None)

    # 把 skip_first_pages / max_pages 傳到 ingest
    text = ingest.load_document_any(
        input_path,
        skip_first_pages=skip_first,
        max_pages=max_pages,
    )

    # chunk 設定依然從 translation 區塊讀
    max_chars = config.get("translation", {}).get("max_chunk_tokens", 1000)
    chunks = ingest.paragraph_chunk_with_overlap(
        text,
        max_paragraphs=3,       
        overlap_paragraphs=1    
    )

    max_chunks = config.get("translation", {}).get("max_chunks", None)
    if max_chunks is not None and max_chunks > 0:
        chunks = chunks[:max_chunks]

    translations = []
    for i, chunk in enumerate(tqdm(chunks, desc="Translating chunks")):
        tgt = translate.translate_chunk(
            chunk,
            src_lang=src_lang,
            tgt_lang=tgt_lang)
        translations.append({"index": i, "src": chunk, "tgt": tgt})

    output_dir = Path(config.get("project", {}).get("output_dir", "outputs"))
    output_dir.mkdir(parents=True, exist_ok=True)
    out_path = output_dir / "result.json"

    import json
    out_path.write_text(json.dumps(translations, ensure_ascii=False, indent=2), encoding="utf-8")

    full_text = "\n\n".join(t["tgt"] for t in translations)
    full_path = output_dir / "result_full.txt"
    full_path.write_text(full_text, encoding="utf-8")

    print(f"Saved translation to {out_path}")
    print(f"Saved full translated text to {full_path}")
