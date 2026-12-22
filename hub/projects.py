"""Project list storage (projects.json) and project creation."""

import json
import os
import shutil

from .config import COPY_IGNORE, PROJECTS_FILE, VERSION_INFO_FILE
from .utils import now_str


def load_projects():
    if not os.path.isfile(PROJECTS_FILE):
        return []
    try:
        with open(PROJECTS_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
        return data if isinstance(data, list) else []
    except (OSError, json.JSONDecodeError):
        return []


def save_projects(projects):
    with open(PROJECTS_FILE, "w", encoding="utf-8") as f:
        json.dump(projects, f, indent=2)


def copy_version_to_project(version: dict, name: str, path: str):
    """Copy an installed engine version into a new project folder. Blocking."""
    os.makedirs(os.path.dirname(path), exist_ok=True)
    shutil.copytree(version["path"], path, dirs_exist_ok=True, ignore=COPY_IGNORE)
    with open(os.path.join(path, VERSION_INFO_FILE), "w", encoding="utf-8") as f:
        json.dump({"project": name, "name": version["name"],
                   "tag": version.get("tag", "")}, f, indent=2)
    return path


def read_project_version(folder: str, default="Unknown"):
    info_file = os.path.join(folder, VERSION_INFO_FILE)
    if os.path.isfile(info_file):
        try:
            with open(info_file, "r", encoding="utf-8") as f:
                return json.load(f).get("name", default)
        except (OSError, json.JSONDecodeError):
            pass
    return default


def make_project_entry(name, path, version):
    return {"name": name, "path": path, "version": version, "created": now_str()}
