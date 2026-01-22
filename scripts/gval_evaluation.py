import os
import sys
import json
import re
import requests
import time  # Rate limiting
from pathlib import Path
from dotenv import load_dotenv
from typing import Dict, Any


# Add project root to sys.path
ROOT = Path(__file__).resolve().parent.parent  # Assuming scripts/ is in root directory
sys.path.insert(0, str(ROOT))  # insert(0) for higher priority


try:
    from ollama_longdoc_trans import utils
except ImportError as e:
    print(f"❌ Import error: {e}")
    print("Please ensure ollama_longdoc_trans/ folder exists and has __init__.py")
    sys.exit(1)


# Load config and API settings
load_dotenv(dotenv_path=ROOT / ".env")  # Specify .env path
config = utils.load_config("config.yaml")
ollama_cfg = utils.get_config_section(config, "ollama")
quality_cfg = utils.get_config_section(config, "quality")


# Get API key from environment variable
api_key = os.getenv(ollama_cfg.get("api_key_env", "OLLAMA_API_KEY"))
if not api_key:
    raise ValueError(f"API key not found in environment variable: {ollama_cfg.get('api_key_env', 'OLLAMA_API_KEY')}")


# Get model from config
model = quality_cfg.get("model", "gpt-oss:120b-cloud")


# Get base URL (prefer OpenAI-compatible mode)
base_url = quality_cfg.get("url", ollama_cfg.get("base_url"))
base_url = base_url.rstrip('/')


def safe_json_parser(content: str) -> Dict[str, Any]:
    """Robust JSON parser that handles imperfect LLM output"""
    print(f"🔧 Debug: Response preview: {content[:200]}...")
    
    # Method 1: Direct parsing
    try:
        return json.loads(content)
    except json.JSONDecodeError:
        pass
    
    # Method 2: JSONDecoder raw_decode (extract first object)
    try:
        decoder = json.JSONDecoder()
        result, idx = decoder.raw_decode(content)
        print(f"🔧 Parsed JSON (used {idx}/{len(content)} chars)")
        return result
    except (json.JSONDecodeError, ValueError):
        pass
    
    # Method 3: Manual extraction of {} block
    start = content.find('{')
    end = content.rfind('}')
    if start != -1 and end > start:
        try:
            return json.loads(content[start:end+1])
        except json.JSONDecodeError:
            pass
    
    # Method 4: Regex fallback (extract scores)
    score_match = re.search(r'"accuracy"\s*:\s*(\d+).*?"fluency"\s*:\s*(\d+)', content, re.DOTALL | re.IGNORECASE)
    if score_match:
        acc, flu = map(int, score_match.groups())
        print("🔧 Fallback: Used regex parsing")
        return {
            "scores": {"accuracy": acc, "fluency": flu},
            "analysis": {"errors": [], "suggestion": "Regex fallback used"},
            "final_verdict": "Partial parse success"
        }
    
    raise ValueError(f"Could not parse LLM response: {content[:500]}...")


def evaluate_translation(source_text: str, translated_text: str) -> Dict[str, Any]:
    """Enhanced G-Eval: CoT + Few-shot"""
    
    # Few-shot examples (3 typical cases)
    few_shot_examples = """
=== FEW-SHOT EXAMPLES ===

Example 1:
Source: "今天天氣很好。"
Translation: "Today's weather is very good."
→ {"scores": {"accuracy": 5, "fluency": 5}, "verdict": "Perfect literal translation"}

Example 2:
Source: "人工智能將改變世界。"
Translation: "AI gonna change da world yo."
→ {"scores": {"accuracy": 4, "fluency": 1}, "verdict": "Meaning correct but grammar too informal"}

Example 3:
Source: "公司位於柏林。"
Translation: "The company is located in Berlin, capital of Germany."
→ {"scores": {"accuracy": 3, "fluency": 5}, "verdict": "Added unnecessary information, accuracy deducted"}
"""
    
    # CoT (Task-oriented Chain-of-Thought)
    CoT_prompt = f"""
You are an MQM-certified translation evaluation expert. Strictly follow this **CoT process**:

## 📋 Evaluation Process (CoT)
1. **STEP 1: Content Comparison** → Compare source vs translation sentence by sentence, mark mistranslations/omissions
2. **STEP 2: Style Analysis** → Check grammar, naturalness, target language conventions
3. **STEP 3: Scoring** → Accuracy (1-5), Fluency (1-5)
4. **STEP 4: Final Verdict** → One professional conclusion

## 🎯 Scoring Categories
- **Accuracy 5**: Zero errors, complete information
- **Accuracy 3**: Core correct, minor detail errors
- **Accuracy 1**: Severe mistranslation/hallucination
- **Fluency 5**: Native-level fluency
- **Fluency 1**: Grammar errors, not fluent

{few_shot_examples}

---

**Actual Evaluation**:
Source: {source_text[:1500]}...
Translation: {translated_text[:1500]}...

**Output JSON following CoT process** (no extra explanation):
{{
    "CoT_step1": ["Issue 1 found", "Issue 2"],
    "CoT_step2": "Style analysis summary",
    "scores": {{"accuracy": number, "fluency": number}},
    "final_verdict": "One professional conclusion"
}}
"""
    
    payload = {
        "model": model,
        "messages": [{"role": "user", "content": CoT_prompt}],
        "stream": False,
        "format": "json"
    }
    
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json"
    }
    
    for attempt in range(3):  # Retry 3 times
        try:
            resp = requests.post(f"{base_url}/api/chat", headers=headers, json=payload, timeout=90)
            resp.raise_for_status()
            data = resp.json()
            
            # Ollama response format
            content = data.get("message", {}).get("content", "")
            if not content:
                content = data.get("choices", [{}])[0].get("message", {}).get("content", "")
            
            if content:
                return safe_json_parser(content)
            
        except requests.RequestException as e:
            print(f"🔧 API error (attempt {attempt+1}): {e}")
            time.sleep(2 ** attempt)  # Exponential backoff
        except Exception as e:
            print(f"🔧 Parse error (attempt {attempt+1}): {e}")
            time.sleep(1)
    
    raise ValueError("All 3 attempts failed")


def main():
    project_cfg = utils.get_config_section(config, "project")
    output_dir = Path(project_cfg.get("output_dir", "outputs")).resolve()
    output_dir.mkdir(exist_ok=True)  # Ensure directory exists
    
    result_json_path = output_dir / project_cfg.get("output_json_file", "result.json")
    
    if not result_json_path.exists():
        raise FileNotFoundError(f"Translation results not found: {result_json_path}")
    
    print(f"📖 Loading: {result_json_path}")
    try:
        with result_json_path.open("r", encoding="utf-8", errors="replace") as f:  # errors="replace" to handle encoding errors
            translations = json.load(f)
    except (UnicodeDecodeError, json.JSONDecodeError) as e:
        print(f"❌ JSON loading failed: {e}")
        print("Please check if file encoding is UTF-8")
        sys.exit(1)
    
    print(f"✓ Loaded {len(translations)} chunks")
    print(f"🔍 Model: {model}")
    print(f"🔗 Base URL: {base_url}\n")
    
    results = []
    for i, chunk_data in enumerate(translations):
        chunk_index = chunk_data.get("index", i)
        source = chunk_data.get("src", "")
        translation = chunk_data.get("tgt", "")
        
        if not source.strip() or not translation.strip():
            print(f"⚠️  Skipping chunk {chunk_index} (empty)")
            continue
        
        print(f"📊 Evaluating chunk {chunk_index}...")
        try:
            result = evaluate_translation(source, translation)
            result["chunk_index"] = chunk_index
            results.append(result)
            
            acc = result.get("scores", {}).get("accuracy", 0)
            flu = result.get("scores", {}).get("fluency", 0)
            verdict = result.get("final_verdict", result.get("verdict", "N/A"))
            
            print(f"  ✅ Accuracy: {acc}/5")
            print(f"  ✅ Fluency: {flu}/5")
            print(f"  💬 {verdict[:100]}...\n")
            
        except Exception as e:
            print(f"  ❌ Error: {str(e)[:100]}")
            results.append({
                "chunk_index": chunk_index,
                "error": str(e),
                "scores": {"accuracy": 0, "fluency": 0}
            })
        
        time.sleep(1)  # Rate limiting to prevent overuse
    
    # Save results
    output_path = output_dir / "gval_evaluation_results.json"
    with output_path.open("w", encoding="utf-8") as f:
        json.dump(results, f, ensure_ascii=False, indent=2)
    
    print(f"💾 Results saved to: {output_path}")
    
    # Summary
    valid_results = [r for r in results if "error" not in r and "scores" in r]
    if valid_results:
        avg_acc = sum(r['scores']['accuracy'] for r in valid_results) / len(valid_results)
        avg_flu = sum(r['scores']['fluency'] for r in valid_results) / len(valid_results)
        
        # Pass rate calculation: use more reasonable standards
        # Option 1: Both dimensions >= 3 (strict)
        passing_strict = sum(1 for r in valid_results 
                             if r['scores']['accuracy'] >= 3 and r['scores']['fluency'] >= 3)
        # Option 2: Average score >= 3.5 (medium)
        passing_medium = sum(1 for r in valid_results 
                            if (r['scores']['accuracy'] + r['scores']['fluency']) / 2 >= 3.5)
        # Option 3: Average score >= 3 (loose)
        passing_loose = sum(1 for r in valid_results 
                           if (r['scores']['accuracy'] + r['scores']['fluency']) / 2 >= 3)
        
        pass_rate_strict = (passing_strict / len(valid_results)) * 100
        pass_rate_medium = (passing_medium / len(valid_results)) * 100
        pass_rate_loose = (passing_loose / len(valid_results)) * 100
        
        # Display score distribution for each chunk
        acc_scores = [r['scores']['accuracy'] for r in valid_results]
        flu_scores = [r['scores']['fluency'] for r in valid_results]
        min_acc, max_acc = min(acc_scores), max(acc_scores)
        min_flu, max_flu = min(flu_scores), max(flu_scores)
        
        print("\n" + "="*60)
        print("📈 EVALUATION SUMMARY")
        print("="*60)
        print(f"Total evaluated: {len(valid_results)} chunks")
        print(f"\nAverage scores:")
        print(f"  Accuracy: {avg_acc:.2f}/5 (range: {min_acc:.0f}-{max_acc:.0f})")
        print(f"  Fluency:  {avg_flu:.2f}/5 (range: {min_flu:.0f}-{max_flu:.0f})")
        print(f"\nPass rates:")
        print(f"  Strict (Accuracy≥3 and Fluency≥3): {pass_rate_strict:.1f}% ({passing_strict}/{len(valid_results)})")
        print(f"  Medium (Average≥3.5): {pass_rate_medium:.1f}% ({passing_medium}/{len(valid_results)})")
        print(f"  Loose (Average≥3): {pass_rate_loose:.1f}% ({passing_loose}/{len(valid_results)})")
        
    else:
        print("⚠️  No valid evaluation results")


if __name__ == "__main__":
    main()
