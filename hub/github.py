"""Fetching engine releases from GitHub."""

import json
import os
import urllib.request

from .config import GITHUB_OWNER, GITHUB_REPO, RELEASES_API, USER_AGENT
from .utils import sanitize_name


class RemoteVersion:
    def __init__(self, name, tag, url, size, published, notes, source):
        self.name = name            # display / folder name
        self.tag = tag
        self.url = url              # zip download url
        self.size = size            # bytes, may be 0 when unknown
        self.published = published
        self.notes = notes
        self.source = source        # "asset" or "source code"

    @property
    def folder_name(self):
        return sanitize_name(self.name)


def http_get_json(url: str):
    req = urllib.request.Request(url, headers={
        "User-Agent": USER_AGENT,
        "Accept": "application/vnd.github+json",
    })
    with urllib.request.urlopen(req, timeout=20) as resp:
        return json.loads(resp.read().decode("utf-8"))


def fetch_remote_versions():
    """Return a list of RemoteVersion objects from the GitHub releases."""
    versions = []
    for rel in http_get_json(RELEASES_API):
        if rel.get("draft"):
            continue
        rel_name = rel.get("name") or rel.get("tag_name") or "Unknown"
        tag = rel.get("tag_name", "")
        published = (rel.get("published_at") or "")[:10]
        notes = (rel.get("body") or "").strip()

        zip_assets = [a for a in rel.get("assets", [])
                      if a.get("name", "").lower().endswith(".zip")]
        if zip_assets:
            for a in zip_assets:
                name = rel_name if len(zip_assets) == 1 else \
                    f"{rel_name} ({os.path.splitext(a['name'])[0]})"
                versions.append(RemoteVersion(
                    name, tag, a["browser_download_url"], a.get("size", 0),
                    published, notes, "asset"))
        else:
            # No uploaded build -> fall back to the source code archive.
            url = (f"https://github.com/{GITHUB_OWNER}/{GITHUB_REPO}"
                   f"/archive/refs/tags/{tag}.zip")
            versions.append(RemoteVersion(
                rel_name, tag, url, 0, published, notes, "source code"))
    return versions
