"""Settings shared by every part of the project. Import these, don't copy them."""
from pathlib import Path

from dotenv import load_dotenv

load_dotenv(Path(__file__).with_name(".env"))  # does nothing if there is no .env

SEED = 20261216

CLAUDE_MODEL = "claude-opus-5-5"

EMBED_MODEL = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"
EMBED_REVISION = "e8f8c211226b894fcb81acc59f3b34ba3efd5f42"  # exact model commit
EMBED_DIM = 384
