# ollama_longdoc_trans/translate.py
import os
from ollama import Client
from . import utils
from dotenv import load_dotenv

load_dotenv()

# Module-level client cache to avoid recreating clients
_client_cache = {}


def get_client(config: dict) -> Client:
    """Create and return Ollama client using config settings (cached per config)."""
    # Use base_url as cache key to reuse clients
    ollama_cfg = config.get("ollama", {})
    base_url = ollama_cfg.get("base_url")
    
    if base_url not in _client_cache:
        api_key_env = ollama_cfg.get("api_key_env")
        api_key = os.environ.get(api_key_env)
        
        if not api_key:
            raise RuntimeError(f"{api_key_env} is not set in environment variables")
        
        _client_cache[base_url] = Client(
            host=base_url,
            headers={"Authorization": f"Bearer {api_key}"},
        )
    
    return _client_cache[base_url]


def translate_chunk(chunk: str, config: dict, src_lang: str = "en", tgt_lang: str = "zh", client: Client = None) -> str:
    """Translate a chunk of text. Client can be provided to avoid recreation."""
    if client is None:
        client = get_client(config)
    
    translation_cfg = utils.get_config_section(config, "translation")
    ollama_cfg = utils.get_config_section(config, "ollama")
    prompt_type = translation_cfg.get("prompt_type", "novel")
    
    system_prompt, user_prompt = utils.load_prompt(
        config, prompt_type, src_lang, tgt_lang, chunk
    )
    
    resp = client.chat(
        model=ollama_cfg["translate_model"],
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt}
        ],
        options={"temperature": translation_cfg.get("temperature", 0.1)}
    )

    # Handle both dict and object responses
    translated_text = resp["message"]["content"] if isinstance(resp, dict) else resp.message.content
    
    # Post-process to remove bilingual format artifacts (arrow format: →)
    # Extract text after arrow if line contains arrow with tab/space separators
    cleaned_lines = []
    for line in translated_text.split('\n'):
        # Check for arrow with tab or space separators (original logic)
        if '→' in line and ('\t→\t' in line or ' → ' in line):
            # Extract text after the last arrow
            parts = line.split('→')
            if len(parts) > 1:
                cleaned_lines.append(parts[-1].strip())
            else:
                cleaned_lines.append(line)
        else:
            cleaned_lines.append(line)
    
    return '\n'.join(cleaned_lines)
