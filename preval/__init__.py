"""Pronunciation evaluation for in-car voice assistants."""
import os
from pathlib import Path

os.environ["HF_HUB_OFFLINE"] = "1"
ROOT = Path(__file__).resolve().parent.parent
