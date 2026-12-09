"""Download local open-source Piper neural TTS binary and voice model ($0, offline)."""

import os
import tarfile
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CACHE_DIR = ROOT / ".cache" / "piper"
PIPER_BIN = CACHE_DIR / "piper" / "piper"
MODEL_NAME = "en_US-ryan-high.onnx"
MODEL_PATH = CACHE_DIR / MODEL_NAME
MODEL_JSON = CACHE_DIR / f"{MODEL_NAME}.json"

PIPER_URL = "https://github.com/rhasspy/piper/releases/download/2023.11.14-2/piper_linux_x86_64.tar.gz"
MODEL_URL = "https://huggingface.co/rhasspy/piper-voices/resolve/main/en/en_US/ryan/high/en_US-ryan-high.onnx"
MODEL_JSON_URL = f"{MODEL_URL}.json"


def ensure_piper():
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    if not PIPER_BIN.exists():
        tgz = CACHE_DIR / "piper.tar.gz"
        print(f"Downloading Piper TTS binary from {PIPER_URL}...")
        urllib.request.urlretrieve(PIPER_URL, tgz)
        with tarfile.open(tgz, "r:gz") as tf:
            tf.extractall(CACHE_DIR)
        tgz.unlink()
        os.chmod(PIPER_BIN, 0o755)
    if not MODEL_PATH.exists():
        print(f"Downloading voice model {MODEL_NAME}...")
        urllib.request.urlretrieve(MODEL_URL, MODEL_PATH)
    if not MODEL_JSON.exists():
        urllib.request.urlretrieve(MODEL_JSON_URL, MODEL_JSON)
    return PIPER_BIN, MODEL_PATH


if __name__ == "__main__":
    b, m = ensure_piper()
    print(f"Ready: {b} using {m}")
