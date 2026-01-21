Ollama Long-Document Translation
Use Python + Ollama Cloud to build a pipeline for long-document translation with a lightweight RAG layer and automatic quality checking.
Goal: take long documents such as PDF / Word files, split them into chunks for stable translation, and perform basic validation using rules and LLMs without requiring an existing reference translation.

Features (MVP)
Load a single document (starting with plain text .txt files).

Split the document into multiple chunks by length while preserving basic structural information.

Use an Ollama Cloud LLM to translate each chunk.

Output the source text and translations as JSON files into the outputs/ directory.

Planned future additions:

RAG: Use surrounding context and a glossary to improve consistency in long documents.

Quality checks: Use LLMs and rules to perform reference-free quality estimation.

Advanced storage: SQLite / Web UI for review.

## Structure

ollama_longdoc_trans/
├─ config.yaml
├─ requirements.txt
├─ README.md
├─ ollama_longdoc_trans/
│  ├─ __init__.py
│  ├─ ingest.py        # Loading + cleaning + chunking
│  ├─ retrieval.py     # Build index + retrieve context/glossary (to be added)
│  ├─ translate.py     # Call Ollama Cloud to perform translation
│  ├─ quality.py       # LLM / rule-based quality checks (to be added)
│  ├─ storage.py       # Store to JSON / SQLite
│  ├─ orchestrator.py  # Orchestrate the entire pipeline
│  └─ utils.py         # Shared utilities (config loading, logging, etc.)
└─ scripts/
   ├─ run_full_pipeline.py
   ├─ run_quality_only.py
   └─ rebuild_index.py

換個文本 >> 挑沒有glossary的
prompt測試 >> 找品質高的命令
Gval Testing >>確認翻譯品質
limit test >>可以跑chuck的上限
comparision with local ollama
