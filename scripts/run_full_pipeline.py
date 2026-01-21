# scripts/run_full_pipeline.py
import sys
from pathlib import Path

#pip install ollama  >> before running this script

# 把專案根目錄（有 ollama_longdoc_trans 的那一層）加進 sys.path
ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT))

from ollama_longdoc_trans import orchestrator, utils


def main():
    # 讀 config
    config_path = "config.yaml"
    config = utils.load_config(config_path)

    # 從 config 裡抓一些基本設定
    project_cfg = config.get("project", {})
    ingest_cfg = config.get("ingest", {})
    translation_cfg = config.get("translation", {})

    # 輸入檔路徑
    input_path = ingest_cfg.get("path", "docs/Lady_Windermeres_Fan_-_Oscar_Wilde.pdf")

    # 語言設定（如果沒有就用預設）
    src_lang = translation_cfg.get("src_lang", "en")
    tgt_lang = translation_cfg.get("tgt_lang", "zh-Hant")  # 你可以改這裡決定繁中

    print(f"Running pipeline on {input_path} ({src_lang} -> {tgt_lang})")

    orchestrator.run_pipeline(
        input_path=input_path,
        src_lang=src_lang,
        tgt_lang=tgt_lang,
        config_path=config_path,
    )


if __name__ == "__main__":
    main()
