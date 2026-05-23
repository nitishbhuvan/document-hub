"""
Document conversion service.
Converts PPTX/DOCX/XLSX/PPT/DOC/PDF to PDF using LibreOffice headless.
Results are cached in uploads/converted/ keyed by file mtime.
"""

import os
import subprocess
import hashlib
import time
import threading
from pathlib import Path

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
CONVERTED_DIR = os.path.join(BASE_DIR, "uploads", "converted")

os.makedirs(CONVERTED_DIR, exist_ok=True)

# Track ongoing conversions to avoid duplicate work
_converting = {}
_converting_lock = threading.Lock()


def _cache_key(file_path):
    """Generate a cache key from file path + modification time."""
    p = Path(file_path)
    if not p.exists():
        return None
    mtime = p.stat().st_mtime
    name = p.stem
    raw = f"{name}_{mtime}"
    return hashlib.md5(raw.encode()).hexdigest()[:12]


def get_converted_path(file_path):
    """
    Get the path to the cached converted PDF.
    Returns None if not yet converted.
    """
    key = _cache_key(file_path)
    if not key:
        return None
    p = Path(file_path)
    converted = os.path.join(CONVERTED_DIR, f"{p.stem}_{key}.pdf")
    if os.path.exists(converted):
        return converted
    return None


def is_converted(file_path):
    """Check if a converted PDF already exists in cache."""
    return get_converted_path(file_path) is not None


def is_converting(file_path):
    """Check if a conversion is currently in progress."""
    with _converting_lock:
        return file_path in _converting


def convert_to_pdf(file_path, timeout=60):
    """
    Convert a file to PDF using LibreOffice headless.
    Returns a dict: {"status": "ready"|"converting"|"error", "path": str|None, "message": str}
    """
    p = Path(file_path)
    if not p.exists():
        return {"status": "error", "path": None, "message": "File not found"}

    ext = p.suffix.lower()

    # Already a PDF — no conversion needed
    if ext == ".pdf":
        return {"status": "ready", "path": file_path, "message": "Already PDF"}

    # Check cache first
    cached = get_converted_path(file_path)
    if cached:
        return {"status": "ready", "path": cached, "message": "From cache"}

    # Check if already converting
    with _converting_lock:
        if file_path in _converting:
            return {"status": "converting", "path": None, "message": "Conversion in progress"}
        _converting[file_path] = True

    try:
        # LibreOffice converts to the output directory using the original filename
        result = subprocess.run(
            [
                "libreoffice", "--headless",
                "--convert-to", "pdf",
                "--outdir", CONVERTED_DIR,
                file_path
            ],
            capture_output=True,
            text=True,
            timeout=timeout,
        )

        if result.returncode != 0:
            return {"status": "error", "path": None,
                    "message": f"LibreOffice error: {result.stderr.strip()[:200]}"}

        # LibreOffice outputs: {converted_dir}/{original_stem}.pdf
        expected = os.path.join(CONVERTED_DIR, f"{p.stem}.pdf")

        if os.path.exists(expected):
            # Rename to include cache key for invalidation
            key = _cache_key(file_path)
            renamed = os.path.join(CONVERTED_DIR, f"{p.stem}_{key}.pdf")
            os.rename(expected, renamed)
            return {"status": "ready", "path": renamed, "message": "Converted"}

        # Sometimes LibreOffice names it differently — search for it
        for f in os.listdir(CONVERTED_DIR):
            if f.startswith(p.stem) and f.endswith(".pdf"):
                return {"status": "ready", "path": os.path.join(CONVERTED_DIR, f),
                        "message": "Converted"}

        return {"status": "error", "path": None,
                "message": "Conversion completed but output file not found"}

    except subprocess.TimeoutExpired:
        return {"status": "error", "path": None,
                "message": "Conversion timed out (file may be too large)"}
    except FileNotFoundError:
        return {"status": "error", "path": None,
                "message": "LibreOffice not installed. Run: sudo apt install libreoffice"}
    except Exception as e:
        return {"status": "error", "path": None, "message": str(e)[:200]}
    finally:
        with _converting_lock:
            _converting.pop(file_path, None)


def get_conversion_status(file_path):
    """
    Non-blocking status check.
    Returns {"status": "ready"|"not_ready"|"converting"|"error", "path": str|None}
    """
    p = Path(file_path)
    if not p.exists():
        return {"status": "error", "path": None}

    if p.suffix.lower() == ".pdf":
        return {"status": "ready", "path": file_path}

    cached = get_converted_path(file_path)
    if cached:
        return {"status": "ready", "path": cached}

    if is_converting(file_path):
        return {"status": "converting", "path": None}

    return {"status": "not_ready", "path": None}
