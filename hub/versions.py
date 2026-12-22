"""Installed engine versions: listing, downloading and removing."""

import json
import os
import shutil
import tempfile
import urllib.request
import zipfile

from .config import (BUILD_SCRIPT, ENGINE_FOLDER, USER_AGENT, VERSION_INFO_FILE,
                     VERSIONS_DIR)
from .github import RemoteVersion
from .utils import find_build_script, find_editor, now_str


def list_installed_versions():
    """Return a list of dicts describing installed engine versions."""
    os.makedirs(VERSIONS_DIR, exist_ok=True)
    result = []
    for entry in sorted(os.listdir(VERSIONS_DIR), key=str.lower):
        full = os.path.join(VERSIONS_DIR, entry)
        if not os.path.isdir(full) or entry.startswith(".") or entry.startswith("crashout_dl_"):
            continue
        info = {"name": entry, "tag": "", "installed": ""}
        info_file = os.path.join(full, VERSION_INFO_FILE)
        if os.path.isfile(info_file):
            try:
                with open(info_file, "r", encoding="utf-8") as f:
                    info.update(json.load(f))
            except (OSError, json.JSONDecodeError):
                pass
        info["path"] = full
        info["has_editor"] = find_editor(full) is not None
        info["has_build_script"] = find_build_script(full) is not None
        result.append(info)
    return result


def download_version(version: RemoteVersion, progress_cb, status_cb):
    """Download + extract a version into EnginesVersions/<name>/CrashOut.

    Blocking - run it in a worker thread.
    progress_cb(done_bytes, total_bytes) / status_cb(text) report progress.
    """
    os.makedirs(VERSIONS_DIR, exist_ok=True)
    target = os.path.join(VERSIONS_DIR, version.folder_name)
    if os.path.exists(target):
        raise FileExistsError(f"'{version.folder_name}' is already installed.")

    tmp_dir = tempfile.mkdtemp(prefix="crashout_dl_", dir=VERSIONS_DIR)
    try:
        zip_path = os.path.join(tmp_dir, "download.zip")
        status_cb(f"Downloading {version.name}...")
        req = urllib.request.Request(version.url, headers={"User-Agent": USER_AGENT})
        with urllib.request.urlopen(req, timeout=60) as resp, open(zip_path, "wb") as out:
            total = int(resp.headers.get("Content-Length") or 0) or version.size
            done = 0
            while True:
                chunk = resp.read(1024 * 256)
                if not chunk:
                    break
                out.write(chunk)
                done += len(chunk)
                progress_cb(done, total)

        status_cb(f"Extracting {version.name}...")
        progress_cb(0, 0)
        extract_dir = os.path.join(tmp_dir, "extract")
        with zipfile.ZipFile(zip_path) as zf:
            zf.extractall(extract_dir)

        # Unwrap single top-level folders (GitHub source archives are wrapped
        # in e.g. "CrashOut-Engine/").
        root = extract_dir
        items = os.listdir(root)
        while (len(items) == 1 and os.path.isdir(os.path.join(root, items[0]))
               and items[0] != ENGINE_FOLDER):
            root = os.path.join(root, items[0])
            items = os.listdir(root)

        if os.path.isdir(os.path.join(root, ENGINE_FOLDER)) and \
                not os.path.isfile(os.path.join(root, BUILD_SCRIPT)):
            # Zip already contains a "CrashOut" engine folder -> use as-is.
            shutil.move(root, target)
        else:
            # Zip contents are the engine root (build_all.bat, CMakeLists.txt...)
            # -> place them in <version>/CrashOut/
            os.makedirs(target)
            shutil.move(root, os.path.join(target, ENGINE_FOLDER))

        with open(os.path.join(target, VERSION_INFO_FILE), "w", encoding="utf-8") as f:
            json.dump({
                "name": version.name,
                "tag": version.tag,
                "source": version.source,
                "installed": now_str(),
            }, f, indent=2)
    finally:
        shutil.rmtree(tmp_dir, ignore_errors=True)
    return target


def remove_version(path: str):
    shutil.rmtree(path)
