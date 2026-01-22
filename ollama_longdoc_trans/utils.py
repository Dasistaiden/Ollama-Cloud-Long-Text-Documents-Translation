import yaml
from pathlib import Path

def load_config(path: str = None) -> dict:
    """Load configuration from YAML file."""
    if path is None:
        path = "config.yaml"
    config_path = Path(path)
    with config_path.open("r", encoding="utf-8") as f:
        return yaml.safe_load(f)

def get_config_section(config: dict, section: str, default: dict = None) -> dict:
    """Helper to safely get a config section with a default."""
    return config.get(section, default or {})

def load_prompt(config: dict, prompt_type: str, src_lang: str, tgt_lang: str, chunk: str) -> tuple[str, str]:
    """Load and render prompt template from config."""
    prompts = config.get("prompts", {})
    prompt_cfg = prompts.get(prompt_type)
    if not prompt_cfg:
        raise ValueError(f"Prompt type '{prompt_type}' not found in config")
    
    # Render variables
    vars_dict = {
        "src_lang": src_lang,
        "tgt_lang": tgt_lang,
        "chunk": chunk
    }
    
    system_prompt = prompt_cfg["system"].format(**vars_dict)
    user_prompt = prompt_cfg["user_template"].format(**vars_dict)
    
    return system_prompt, user_prompt
