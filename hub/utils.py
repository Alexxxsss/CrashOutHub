"""Small helper functions."""

import os
import re
from datetime import datetime

from .config import BUILD_SCRIPT, EDITOR_RELATIVE_PATH, ENGINE_FOLDER


def sanitize_name(name: str) -> str:
    """Make a string safe to use as a Windows folder name."""
    name = re.sub(r'[<>:"/\\|?*\x00-\x1f]', "_", name).strip().rstrip(".")
    return name or "Unnamed"


def human_size(num: float) -> str:
    for unit in ("B", "KB", "MB", "GB"):
        if num < 1024:
            return f"{num:.1f} {unit}"
        num /= 1024
    return f"{num:.1f} TB"


def now_str() -> str:
    return datetime.now().strftime("%Y-%m-%d %H:%M")


def open_in_explorer(path: str):
    if os.path.exists(path):
        os.startfile(path)  # Windows only


def find_editor(base: str):
    """Return the Editor.exe path for a version/project folder, or None."""
    for rel in (EDITOR_RELATIVE_PATH, os.path.join("bin", "Release", "Editor.exe")):
        path = os.path.join(base, rel)
        if os.path.isfile(path):
            return path
    return None


def find_build_script(base: str):
    """Return the build_all.bat path for a version/project folder, or None."""
    for rel in (os.path.join(ENGINE_FOLDER, BUILD_SCRIPT), BUILD_SCRIPT):
        path = os.path.join(base, rel)
        if os.path.isfile(path):
            return path
    return None
