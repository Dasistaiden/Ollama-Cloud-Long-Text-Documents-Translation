import yaml
from pathlib import Path

def load_config(path: str = "config.yaml") -> dict:
    config_path = Path(path)
    with config_path.open("r", encoding="utf-8") as f:
        return yaml.safe_load(f)