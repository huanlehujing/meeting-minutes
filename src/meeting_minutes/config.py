from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[2]
CONFIG_PATH = ROOT / "config" / "config.yaml"
SECRETS_PATH = ROOT / "config" / "secrets.yaml"
DATA_DIR = ROOT / "data"
UPLOAD_DIR = DATA_DIR / "uploads"


def load_config() -> dict:
    with open(CONFIG_PATH, encoding="utf-8") as f:
        return yaml.safe_load(f)


def load_secrets() -> dict:
    with open(SECRETS_PATH, encoding="utf-8") as f:
        return yaml.safe_load(f)
