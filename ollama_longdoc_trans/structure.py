"""
Simplified script formatting: 3 rules
1. Empty lines between SETTING/CHARACTER/STAGE
2. No empty lines between DIALOGUE/STAGE within CHARACTER
3. DIALOGUE within CHARACTER on same line
"""
import re
from typing import List, Dict, Any


class StructureProcessor:
    def __init__(self, config: Dict[str, Any]):
        self.drama_mode = config.get("translation", {}).get("drama_mode", False)
    
    def preprocess_chunk(self, raw_chunk: str, chunk_type: str = "page") -> str:
        return raw_chunk if chunk_type == "page" and self.drama_mode else re.sub(r'\n\s*\n\s*\n', '\n\n', raw_chunk)
    
    def _classify_line(self, line: str) -> str:
        line = line.strip()
        if not line:
            return "EMPTY"
        
        # Stage directions
        if re.match(r'^\(|\（', line):
            return "STAGE"
        
        # Character names (Chinese and English)
        if (re.match(r'^[A-Z][A-Z\s\-\'\.]+[\.\:]\s*$', line) or 
            re.match(r'^[\u4e00-\u9fff]+[:：]\s*$', line)):
            return "CHARACTER"
        
        # Setting (after SCENE)
        if re.match(r'^SCENE|^ACT|^第一幕|^第二幕', line, re.I):
            return "SETTING"
        
        return "DIALOGUE"
    
    def postprocess_translation(self, original: str, translated: str) -> str:
        if not self.drama_mode:
            return translated
        
        orig_lines = original.splitlines()
        trans_lines = translated.splitlines()
        
        # Handle mismatched line counts gracefully
        max_lines = max(len(orig_lines), len(trans_lines))
        orig_lines.extend([""] * (max_lines - len(orig_lines)))
        trans_lines.extend([""] * (max_lines - len(trans_lines)))
        
        result = [""]
        current_block = None  # CHARACTER/STAGE/SETTING
        
        for orig_line, trans_line in zip(orig_lines, trans_lines):
            line_type = self._classify_line(orig_line)
            
            # Rule 1: Empty line before new block
            if line_type in ("SETTING", "CHARACTER", "STAGE") and current_block != line_type:
                result.append("")
                current_block = line_type
            
            # Rule 2&3: Continuous within CHARACTER block
            if current_block == "CHARACTER" and line_type in ("DIALOGUE", "STAGE"):
                if result and result[-1].strip():
                    result[-1] += " " + trans_line.strip()
                else:
                    result.append(trans_line.strip())
                continue
            
            result.append(trans_line.rstrip())
            current_block = line_type
        
        return '\n'.join(result) + '\n'
    
    def merge_translations(self, translations: List[Dict]) -> str:
        if not self.drama_mode:
            return '\n\n'.join(t['tgt'] for t in translations)
        return '\n\n'.join(f"\n--- Page {t.get('index', 0)+1} ---" + t['tgt'] for t in translations)
