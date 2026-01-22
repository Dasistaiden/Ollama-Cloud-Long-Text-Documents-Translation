#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Simple Gval Evaluation Script

Basic evaluation using LLM-as-a-judge approach, following the notebook's simple pattern.
"""

import os
import sys
import json
import re
from pathlib import Path
from dotenv import load_dotenv
import requests
from tqdm import tqdm

# Add project root to sys.path
ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT))

from ollama_longdoc_trans import utils


def llm_judge(task_description: str, criteria: str, candidate: str, reference: str, 
              model: str, endpoint: str, api_key: str) -> tuple[float, str]:
    """
    Use an LLM as judge: returns a score (0-1) and a reasoning string.
    Simple version following the notebook approach.
    """
    prompt = f"""You are an evaluator for the following task.

Task: {task_description}

Evaluation Criteria: {criteria}

Candidate output:
\"\"\"{candidate}\"\"\"

Reference / Ground-truth:
\"\"\"{reference}\"\"\"

Please output a score between 0 and 1 (higher is better), followed by a short reasoning.

Format:
SCORE: <score>
REASON: <text>"""

    payload = {
        "model": model,
        "messages": [{"role": "user", "content": prompt}],
        "temperature": 0.0,
        "max_tokens": 300
    }
    
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json"
    }
    
    try:
        resp = requests.post(endpoint, headers=headers, json=payload, timeout=60)
        resp.raise_for_status()
        data = resp.json()
        content = data["choices"][0]["message"]["content"]
    except Exception as e:
        return 0.0, f"API call failed: {str(e)}"
    
    # Parse response - simple regex like in notebook
    m = re.search(r"SCORE\s*:\s*([0-9]*\.?[0-9]+)", content, re.IGNORECASE)
    if not m:
        return 0.0, f"Could not parse score. Response: {content[:200]}"
    
    score = float(m.group(1))
    # Clamp to 0-1
    score = max(0.0, min(1.0, score))
    
    # Extract reason
    reason_match = re.search(r"REASON\s*:\s*(.+)", content, re.IGNORECASE | re.DOTALL)
    reason = reason_match.group(1).strip() if reason_match else content[:200]
    
    return score, reason


def evaluate_translation(source: str, translation: str, model: str, endpoint: str, api_key: str) -> dict:
    """Evaluate a translation on basic dimensions."""
    task = "Evaluate translation quality from English to Traditional Chinese."
    
    # Simple criteria
    criteria_adequacy = "Check how well the translation conveys the meaning from the source."
    criteria_fluency = "Evaluate how natural and fluent the translation is in Chinese."
    
    # Evaluate adequacy
    score_adequacy, reason_adequacy = llm_judge(
        task, criteria_adequacy, translation, source, model, endpoint, api_key
    )
    
    # Evaluate fluency
    score_fluency, reason_fluency = llm_judge(
        task, criteria_fluency, translation, source, model, endpoint, api_key
    )
    
    # Overall score (simple average)
    overall = (score_adequacy + score_fluency) / 2.0
    
    return {
        "adequacy": score_adequacy,
        "fluency": score_fluency,
        "overall": overall
    }


def main():
    """Main entry point."""
    # Load config
    config = utils.load_config("config.yaml")
    quality_cfg = utils.get_config_section(config, "quality")
    ollama_cfg = utils.get_config_section(config, "ollama")
    project_cfg = utils.get_config_section(config, "project")
    
    # Load API settings
    load_dotenv()
    endpoint = "https://ollama.com/v1/chat/completions"
    api_key = os.getenv(ollama_cfg.get("api_key_env", "OLLAMA_API_KEY"))
    model = quality_cfg.get("model", "gpt-oss:120b-cloud")
    
    if not api_key:
        raise ValueError("API key not found in environment variables")
    
    # Load translation results
    output_dir = Path(project_cfg.get("output_dir", "outputs"))
    result_json_path = output_dir / project_cfg.get("output_json_file", "result.json")
    
    if not result_json_path.exists():
        raise FileNotFoundError(f"Translation results not found: {result_json_path}")
    
    print(f"📖 Loading: {result_json_path}")
    with result_json_path.open("r", encoding="utf-8") as f:
        translations = json.load(f)
    
    print(f"✓ Loaded {len(translations)} chunks\n")
    print(f"🔍 Evaluating with model: {model}\n")
    
    # Evaluate each chunk
    results = []
    for chunk_data in tqdm(translations, desc="Evaluating"):
        chunk_index = chunk_data.get("index", 0)
        source = chunk_data.get("src", "")
        translation = chunk_data.get("tgt", "")
        
        if not source or not translation:
            print(f"⚠️  Skipping chunk {chunk_index} (empty)")
            continue
        
        scores = evaluate_translation(source, translation, model, endpoint, api_key)
        results.append({
            "chunk": chunk_index,
            **scores
        })
    
    # Print results
    print("\n" + "="*60)
    print("📊 EVALUATION RESULTS")
    print("="*60)
    
    for result in results:
        print(f"\nChunk {result['chunk']}:")
        print(f"  Adequacy:  {result['adequacy']:.3f}")
        print(f"  Fluency:   {result['fluency']:.3f}")
        print(f"  Overall:   {result['overall']:.3f}")
    
    # Summary
    if results:
        avg_adequacy = sum(r['adequacy'] for r in results) / len(results)
        avg_fluency = sum(r['fluency'] for r in results) / len(results)
        avg_overall = sum(r['overall'] for r in results) / len(results)
        
        print("\n" + "="*60)
        print("📈 SUMMARY")
        print("="*60)
        print(f"Average Adequacy:  {avg_adequacy:.3f}")
        print(f"Average Fluency:   {avg_fluency:.3f}")
        print(f"Average Overall:   {avg_overall:.3f}")
        print("="*60) 
    
    # Save results
    output_path = output_dir / "simple_gval_results.json"
    with output_path.open("w", encoding="utf-8") as f:
        json.dump(results, f, ensure_ascii=False, indent=2)
    print(f"\n💾 Results saved to: {output_path}")


if __name__ == "__main__":
    main()
