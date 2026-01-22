# Ollama Long-Document Translation

A Python-based translation pipeline for long documents using Ollama Cloud API. This project enables automated translation of PDF documents with intelligent chunking, structure preservation, and reference-free quality evaluation using G-Eval methodology.

## Overview

This project provides a complete workflow for translating long documents (PDFs, scripts, novels, job descriptions) from one language to another. It handles document ingestion, intelligent chunking, translation via Ollama Cloud API, structure preservation, and quality evaluation without requiring reference translations.

## Features

### ✅ Implemented

- **Document Ingestion**: Load PDF documents with configurable page skipping and limits
- **Intelligent Chunking**: 
  - Page-based chunking (one page = one chunk)
  - Paragraph-based chunking with overlap support
- **Translation Pipeline**: 
  - Ollama Cloud API integration
  - Customizable prompts for different document types (drama scripts, novels, job descriptions)
  - Structure-aware processing for drama scripts
- **Quality Evaluation**: 
  - G-Eval based evaluation using LLM-as-a-judge
  - Multi-dimensional scoring (Accuracy, Fluency)
  - Reference-free quality assessment
  - Statistical reporting with pass rates
- **Output Management**: 
  - JSON format with source and translation pairs
  - Full text output with page markers
  - Evaluation reports with detailed scores

### 🔮 Future Enhancements

- RAG: Use surrounding context and glossary for consistency
- Advanced storage: SQLite / Web UI for review
- Batch processing for multiple documents
- **Future plan**: Add more genres of documents to make it more compatible

## Project Structure

```
presentation/
├── config.yaml                    # Main configuration file
├── requirements.txt               # Python dependencies
├── readme.md                      # This file
├── .env                           # Environment variables (OLLAMA_API_KEY)
│
├── ollama_longdoc_trans/          # Core package
│   ├── __init__.py
│   ├── ingest.py                  # PDF loading and chunking
│   ├── translate.py               # Ollama Cloud API translation
│   ├── structure.py               # Structure-aware processing (drama scripts)
│   ├── orchestrator.py            # Main pipeline orchestration
│   └── utils.py                   # Configuration and utility functions
│
├── scripts/                       # Executable scripts
│   ├── run_full_pipeline.py       # Run complete translation pipeline
│   └── gval_evaluation.py         # Run quality evaluation on translations
│
├── docs/                          # Input documents
│   └── *.pdf                      # PDF files to translate
│
└── outputs/                       # Generated outputs
    ├── result.json                # Translation results (source + target pairs)
    ├── result_full.txt            # Full translated text
    └── gval_evaluation_results.json  # Quality evaluation report
```

## Scripts

### `scripts/run_full_pipeline.py`

Runs the complete translation pipeline:
1. Loads PDF document
2. Chunks document based on strategy (page/paragraph)
3. Translates each chunk using Ollama Cloud API
4. Applies structure-aware post-processing (if drama_mode enabled)
5. Saves results to JSON and TXT files

**Usage:**
```bash
python scripts/run_full_pipeline.py
```

### `scripts/gval_evaluation.py`

Performs quality evaluation on translated chunks:
1. Loads translation results from `outputs/result.json`
2. Evaluates each chunk using G-Eval methodology
3. Scores on Accuracy and Fluency dimensions (1-5 scale)
4. Generates statistical summary with pass rates
5. Saves detailed evaluation report

**Usage:**
```bash
python scripts/gval_evaluation.py
```

## Configuration (`config.yaml`)

All settings are configurable through `config.yaml`. Key sections:

### `project`
- `name`: Project name
- `output_dir`: Directory for output files (default: `"outputs"`)
- `output_json_file`: JSON output filename (default: `"result.json"`)
- `output_txt_file`: Full text output filename (default: `"result_full.txt"`)

### `ollama`
- `base_url`: Ollama Cloud API base URL (default: `"https://api.ollama.com"`)
- `api_key_env`: Environment variable name for API key (default: `"OLLAMA_API_KEY"`)
- `translate_model`: Model for translation (e.g., `"deepseek-v3.1:671b-cloud"`)

**Note:** Set `OLLAMA_API_KEY` in your `.env` file or environment variables.

### `ingest`
- `input_path`: Path to input PDF file (e.g., `"docs/Lady_Windermeres_Fan_-_Oscar_Wilde.pdf"`)
- `chunk_strategy`: Chunking method - `"page"` or `"paragraph"`
- `skip_first_pages`: Number of pages to skip from start (default: `0`)
- `max_pages`: Maximum pages to process (for page mode, default: `None`)
- `paragraph`: Paragraph mode settings
  - `max_paragraphs`: Paragraphs per chunk (default: `5`)
  - `overlap_paragraphs`: Overlapping paragraphs between chunks (default: `2`)

### `translation`
- `drama_mode`: Enable structure-aware processing for drama scripts (default: `false`)
- `prompt_type`: Prompt template to use - `"drama_script"`, `"novel"`, or `"job_description"`
- `temperature`: LLM temperature (0.0-1.0, default: `0.2`)
- `src_lang`: Source language code (e.g., `"en"`)
- `tgt_lang`: Target language code (e.g., `"zh-Hant"`)
- `style`: Translation style - `"formal"`, `"neutral"`, or `"casual"` (default: `"formal"`)
- `preserve_formatting`: Preserve original paragraph structure (default: `true`)

### `quality`
- `url`: API base URL for quality evaluation (default: `"https://api.ollama.com"`)
- `enable`: Enable quality evaluation (default: `true`)
- `model`: Model for evaluation (e.g., `"gpt-oss:120b-cloud"`)
- `n_runs`: Number of evaluation runs per chunk (default: `1`)
- `scale`: Score scale (default: `"0-100"`)
- `pass_threshold`: Minimum score to pass (default: `80`)

### `structure`
- `page_break_marker`: Marker format for page breaks in output (default: `"--- Page {page_num} ---"`)

### `prompts`
Customizable prompt templates for different document types:
- `drama_script`: Specialized prompts for drama/play scripts with structure preservation
- `novel`: General literary translation prompts
- `job_description`: Job description translation prompts

Each prompt type has:
- `system`: System prompt template
- `user_template`: User prompt template with variables (`{src_lang}`, `{tgt_lang}`, `{chunk}`)

## Quick Start

1. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

2. **Set up environment:**
   - Create `.env` file in project root
   - Add: `OLLAMA_API_KEY=your_api_key_here`

3. **Configure settings:**
   - Edit `config.yaml` to set input path, languages, and other preferences

4. **Run translation:**
   ```bash
   python scripts/run_full_pipeline.py
   ```

5. **Evaluate quality:**
   ```bash
   python scripts/gval_evaluation.py
   ```

## Output Files

### `outputs/result.json`
JSON array with translation pairs:
```json
[
  {
    "index": 0,
    "src": "Original text...",
    "tgt": "Translated text..."
  }
]
```

### `outputs/result_full.txt`
Complete translated document with page markers (if applicable).

### `outputs/gval_evaluation_results.json`
Quality evaluation report with:
- Per-chunk scores (Accuracy, Fluency)
- Statistical summary (averages, ranges, pass rates)
- Detailed analysis for each chunk

## Workflow

1. **Document Ingestion**: PDF is loaded and split into chunks
2. **Translation**: Each chunk is translated using Ollama Cloud API
3. **Post-processing**: Structure-aware formatting applied (if drama_mode enabled)
4. **Quality Evaluation**: G-Eval methodology assesses translation quality
5. **Output**: Results saved in multiple formats for review

## Notes

- The project uses Ollama Cloud API (not local Ollama)
- API key must be set in environment variables
- Drama mode provides specialized formatting for play scripts
- Quality evaluation is reference-free (no ground truth required)
- All prompts and evaluation criteria are customizable via config
