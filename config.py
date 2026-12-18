import os
from pathlib import Path
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent
load_dotenv(ROOT / ".env")
MODEL = os.getenv("JARVIS_MODEL", "gpt-5-mini")
TRANSCRIBE = os.getenv("JARVIS_TRANSCRIBE", "gpt-transcribe")
