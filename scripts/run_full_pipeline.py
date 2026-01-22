# scripts/run_full_pipeline.py
import sys
from pathlib import Path

# pip install ollama >> before running this script

# Add project root to sys.path
ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT))

from ollama_longdoc_trans import orchestrator, utils


def main():
    config_path = "config.yaml"
    config = utils.load_config(config_path)

    # Get settings from config
    ingest_cfg = utils.get_config_section(config, "ingest")
    translation_cfg = utils.get_config_section(config, "translation")
    
    input_path = ingest_cfg.get("input_path")
    src_lang = translation_cfg.get("src_lang")
    tgt_lang = translation_cfg.get("tgt_lang")

    print(f"Running pipeline on {input_path} ({src_lang} -> {tgt_lang})")

    orchestrator.run_pipeline(
        input_path=input_path,
        src_lang=src_lang,
        tgt_lang=tgt_lang,
        config_path=config_path,
    )


if __name__ == "__main__":
    main()
