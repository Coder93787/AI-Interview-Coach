"""
AI Mock Interview Coach - Configuration & Environment Secrets
ALTA BUILDER 30 - Track B
"""

import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
DB_PATH = os.environ.get("DB_PATH", str(BASE_DIR / "interview_coach.db"))
STATIC_DIR = BASE_DIR / "public"

# Gemini API Configuration
GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY", "").strip()

# Default to gemini-1.5-flash or gemini-2.0-flash
GEMINI_MODEL = os.environ.get("GEMINI_MODEL", "gemini-1.5-flash")
GEMINI_API_ENDPOINT = f"https://generativelanguage.googleapis.com/v1beta/models/{GEMINI_MODEL}:generateContent"

# Server Host and Port
HOST = os.environ.get("HOST", "0.0.0.0")
PORT = int(os.environ.get("PORT", 8080))

# Rate Limiting & Safety Defaults
RATE_LIMIT_PER_MINUTE = int(os.environ.get("RATE_LIMIT_PER_MINUTE", 30))
MAX_ANSWER_CHARS = 4000
CACHE_TTL_SECONDS = 86400 * 7  # 7 days caching for common questions
