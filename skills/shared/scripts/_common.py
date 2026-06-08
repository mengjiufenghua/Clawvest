"""Shared utilities for clawvest skill scripts."""

import json
import os
from pathlib import Path
from typing import Any

from config.settings import settings


def get_project_root() -> Path:
    return Path(__file__).parent.parent.parent


def get_upload_dir() -> Path:
    upload_dir = Path(settings.upload_dir)
    upload_dir.mkdir(parents=True, exist_ok=True)
    return upload_dir


def load_json_env(var_name: str, default: Any = None) -> Any:
    value = os.getenv(var_name)
    if value:
        try:
            return json.loads(value)
        except json.JSONDecodeError:
            return value
    return default
