"""Paths and constants used across the hub."""

import os
import shutil
import sys

# --------------------------------------------------------------------- GitHub
GITHUB_OWNER = "Alexxxsss"
GITHUB_REPO = "CrashOut"
RELEASES_API = f"https://api.github.com/repos/{GITHUB_OWNER}/{GITHUB_REPO}/releases"
USER_AGENT = "CrashOutHub/1.0"

# ---------------------------------------------------------------------- Paths
if getattr(sys, "frozen", False):          # packaged with PyInstaller etc.
    APP_DIR = os.path.dirname(sys.executable)
    RESOURCE_DIR = getattr(sys, "_MEIPASS", APP_DIR)
else:
    APP_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    RESOURCE_DIR = APP_DIR

ASSETS_DIR = os.path.join(RESOURCE_DIR, "assets")
LOGO_PNG = os.path.join(ASSETS_DIR, "logo.png")
LOGO_ICO = os.path.join(ASSETS_DIR, "logo.ico")

VERSIONS_DIR = os.path.join(APP_DIR, "EnginesVersions")
PROJECTS_FILE = os.path.join(APP_DIR, "projects.json")
VERSION_INFO_FILE = ".crashout_version.json"   # written inside each version / project

DEFAULT_PROJECTS_DIR = os.path.join(os.path.expanduser("~"), "Documents", "CrashOut Projects")

# --------------------------------------------------------------------- Engine
ENGINE_FOLDER = "CrashOut"                       # engine root inside a version / project
BUILD_SCRIPT = "build_all.bat"                   # lives in the engine root
BUILD_ARGS = ["release", "--no-pause"]           # only Release is needed for Editor.exe
EDITOR_RELATIVE_PATH = os.path.join(ENGINE_FOLDER, "bin", "Release", "Editor.exe")
COPY_IGNORE = shutil.ignore_patterns("out", ".vs")  # CMake cache has absolute paths
