from pathlib import Path
import json
from . import utils, ingest, translate, structure
from tqdm import tqdm


def run_pipeline(input_path: str, src_lang: str, tgt_lang: str, config_path: str = "config.yaml"):
    """Main pipeline: load → structure → translate → save."""
    
    # Simplified config loading
    config = utils.load_config(config_path)
    ingest_cfg = utils.get_config_section(config, "ingest")
    translation_cfg = utils.get_config_section(config, "translation")
    project_cfg = utils.get_config_section(config, "project")
    
    # Load and chunking (unified entry point)
    if ingest_cfg.get("chunk_strategy") == "page":
        chunks = ingest.load_pdf(input_path, 
                               ingest_cfg.get("skip_first_pages", 0),
                               ingest_cfg.get("max_pages"))
        mode = "Page"
    else:
        text = ingest.load_pdf_text(input_path, ingest_cfg.get("skip_first_pages", 0))
        chunks = ingest.paragraph_chunk_with_overlap(
            text,
            ingest_cfg.get("max_paragraphs", 5),
            ingest_cfg.get("overlap_paragraphs", 2)
        )
        mode = "Paragraph"
    
    print(f"{mode} mode: {len(chunks)} chunks loaded")
    
    # Limit chunks
    max_chunks = translation_cfg.get("max_chunks")
    if max_chunks and max_chunks > 0:
        chunks = chunks[:max_chunks]
        print(f"Limited to {max_chunks} chunks")
    
    # Structure processing + translation
    processor = structure.StructureProcessor(config)
    translations = []
    
    # Reuse client for all translations (performance optimization)
    client = translate.get_client(config)
    
    for i, chunk in enumerate(tqdm(chunks, desc="Translating")):
        # Preprocessing
        structured_chunk = processor.preprocess_chunk(chunk)
        
        # Translation (reuse client)
        tgt = translate.translate_chunk(structured_chunk, config, src_lang, tgt_lang, client=client)
        
        # Post-processing (structure repair)
        fixed_tgt = processor.postprocess_translation(chunk, tgt)
        translations.append({"index": i, "src": chunk, "tgt": fixed_tgt})
    
    # Save
    output_dir = Path(project_cfg["output_dir"])
    output_dir.mkdir(parents=True, exist_ok=True)
    
    # JSON
    json_path = output_dir / project_cfg.get("output_json_file", "result.json")
    try:
        json_path.write_text(json.dumps(translations, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"✓ JSON: {json_path}")
    except (IOError, OSError) as e:
        print(f"❌ Failed to save JSON: {e}")
        raise
    
    # TXT (smart merge)
    txt_path = output_dir / project_cfg.get("output_txt_file", "result.txt")
    try:
        full_text = processor.merge_translations(translations)
        txt_path.write_text(full_text, encoding="utf-8")
        print(f"✓ TXT:  {txt_path} ({len(translations)} chunks)")
    except (IOError, OSError) as e:
        print(f"❌ Failed to save TXT: {e}")
        raise   