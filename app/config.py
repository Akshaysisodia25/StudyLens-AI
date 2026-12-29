import os
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
DATA = Path(os.getenv('DATA_DIR', str(ROOT / 'data')))
URL = os.getenv('OLLAMA_URL', 'http://localhost:11434')
CHAT = os.getenv('CHAT_MODEL', 'llama3.2:3b')
EMBED = os.getenv('EMBED_MODEL', 'nomic-embed-text')
MIN_SIM = float(os.getenv('MIN_SIM', '.45'))
IMG_MIN_SIM = float(os.getenv('IMG_MIN_SIM', '.50'))
TOP_K = 4
MAX_BYTES = 100 * 1024 * 1024
FAKE = os.getenv('FAKE_MODELS') == '1'
