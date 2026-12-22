"""The "Engine Versions" page: installed versions + downloads from GitHub."""

import os
import threading
from tkinter import messagebox

import customtkinter as ctk

from .. import theme
from ..config import BUILD_SCRIPT, VERSIONS_DIR
from ..github import RemoteVersion, fetch_remote_versions
from ..utils import find_build_script, find_editor, human_size, open_in_explorer
from ..versions import download_version, list_installed_versions, remove_version


class VersionsPage(ctk.CTkFrame):
    def __init__(self, master, app):
        super().__init__(master, fg_color="transparent")
        self.app = app
        self.installed = []
        self.remote_versions = []
        self.remote_error = None
        self.remote_loaded = False

        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(2, weight=1)
        self.grid_rowconfigure(4, weight=1)

        header = ctk.CTkFrame(self, fg_color="transparent")
        header.grid(row=0, column=0, sticky="ew", padx=24, pady=(22, 6))
        ctk.CTkLabel(header, text="Engine Versions", font=theme.title_font()).pack(side="left")
        theme.secondary_button(header, "Open Folder", lambda: open_in_explorer(VERSIONS_DIR),
                               width=110).pack(side="right")
        theme.primary_button(header, "Refresh", self.refresh_all, width=100).pack(
            side="right", padx=8)

        ctk.CTkLabel(self, text="Installed", font=theme.heading_font()).grid(
            row=1, column=0, sticky="w", padx=26, pady=(8, 4))
        self.installed_list = theme.scroll_list(self, height=160)
        self.installed_list.grid(row=2, column=0, sticky="nsew", padx=24, pady=(0, 8))

        ctk.CTkLabel(self, text="Available on GitHub", font=theme.heading_font()).grid(
            row=3, column=0, sticky="w", padx=26, pady=(8, 4))
        self.remote_list = theme.scroll_list(self, height=160)
        self.remote_list.grid(row=4, column=0, sticky="nsew", padx=24, pady=(0, 14))

    def refresh_all(self):
        self.refresh()
        self.refresh_remote()

    # ------------------------------------------------------------ installed
    def refresh(self):
        theme.clear(self.installed_list)
        self.installed = list_installed_versions()
        if not self.installed:
            theme.empty_message(self.installed_list, "No engine versions installed yet.")
        for i, v in enumerate(self.installed):
            self._installed_row(i, v)
        self._render_remote()

    def _installed_row(self, i, v):
        row = theme.card(self.installed_list)
        row.grid(row=i, column=0, sticky="ew", pady=4, padx=4)
        row.grid_columnconfigure(0, weight=1)
        ctk.CTkLabel(row, text=v["name"], anchor="w", font=theme.font(15, "bold")).grid(
            row=0, column=0, sticky="w", padx=14, pady=(8, 0))

        details = []
        if v.get("tag"):
            details.append(f"Tag: {v['tag']}")
        if v.get("installed"):
            details.append(f"Installed: {v['installed']}")
        theme.muted_label(row, "   |   ".join(details)).grid(
            row=1, column=0, sticky="w", padx=14, pady=(0, 8))

        ctk.CTkLabel(row, text="Built" if v["has_editor"] else "Not built",
                     text_color=theme.SUCCESS if v["has_editor"] else theme.TEXT_MUTED).grid(
            row=0, column=1, rowspan=2, padx=8)
        if v["has_build_script"]:
            theme.secondary_button(row, "Rebuild" if v["has_editor"] else "Build",
                                   lambda: self.app.build(v["name"], v["path"]),
                                   width=80).grid(row=0, column=2, rowspan=2, padx=4)
        theme.secondary_button(row, "Show", lambda: open_in_explorer(v["path"]),
                               width=70).grid(row=0, column=3, rowspan=2, padx=4)
        theme.danger_button(row, "Remove", lambda: self.remove(v)).grid(
            row=0, column=4, rowspan=2, padx=(4, 14))

    def remove(self, v):
        if not messagebox.askyesno("Remove version",
                                   f"Delete engine version '{v['name']}' from disk?\n\n"
                                   "Existing projects are not affected."):
            return
        self.app.run_task(f"Removing {v['name']}...", lambda: remove_version(v["path"]),
                          lambda r, e: self.refresh())

    # --------------------------------------------------------------- remote
    def refresh_remote(self):
        self.remote_loaded = False
        theme.clear(self.remote_list)
        theme.empty_message(self.remote_list, "Loading releases from GitHub...")

        def worker():
            try:
                versions, err = fetch_remote_versions(), None
            except Exception as exc:  # noqa: BLE001
                versions, err = [], exc
            self.after(0, lambda: self._remote_done(versions, err))

        threading.Thread(target=worker, daemon=True).start()

    def _remote_done(self, versions, err):
        self.remote_versions, self.remote_error = versions, err
        self.remote_loaded = True
        self._render_remote()

    def _render_remote(self):
        if not self.remote_loaded:
            return
        theme.clear(self.remote_list)
        if self.remote_error:
            theme.empty_message(self.remote_list,
                                f"Could not load releases:\n{self.remote_error}",
                                color=theme.ERROR)
            return
        if not self.remote_versions:
            theme.empty_message(self.remote_list, "No releases found.")
            return
        installed = {v["name"] for v in self.installed} | \
                    {os.path.basename(v["path"]) for v in self.installed}
        for i, rv in enumerate(self.remote_versions):
            self._remote_row(i, rv, rv.name in installed or rv.folder_name in installed)

    def _remote_row(self, i, rv: RemoteVersion, is_installed):
        row = theme.card(self.remote_list)
        row.grid(row=i, column=0, sticky="ew", pady=4, padx=4)
        row.grid_columnconfigure(0, weight=1)
        ctk.CTkLabel(row, text=rv.name, anchor="w", font=theme.font(15, "bold")).grid(
            row=0, column=0, sticky="w", padx=14, pady=(8, 0))
        details = [f"Tag: {rv.tag}", f"Published: {rv.published}", f"Package: {rv.source}"]
        if rv.size:
            details.append(human_size(rv.size))
        theme.muted_label(row, "   |   ".join(details)).grid(
            row=1, column=0, sticky="w", padx=14)
        ctk.CTkLabel(row, text=rv.notes, anchor="w", justify="left", wraplength=560).grid(
            row=2, column=0, sticky="w", padx=14, pady=(2, 8))

        if is_installed:
            ctk.CTkButton(row, text="Installed", width=110, state="disabled",
                          fg_color=theme.CARD_BORDER).grid(row=0, column=1, rowspan=3, padx=14)
        else:
            theme.primary_button(row, "Download", lambda: self.download(rv), width=110).grid(
                row=0, column=1, rowspan=3, padx=14)

    def download(self, rv: RemoteVersion):
        def task():
            return download_version(rv, self.app.set_progress, self.app.set_busy_text)

        def done(result, error):
            self.refresh()
            if error:
                return
            self.app.set_status(f"Installed {rv.name}")
            if find_editor(result) is not None:
                return
            if find_build_script(result):
                if messagebox.askyesno(
                        "CrashOut Hub",
                        f"{rv.name} was downloaded as source code.\n\n"
                        f"Build it now with {BUILD_SCRIPT}? (requires Visual Studio "
                        "with C++ tools)\n\nProjects created from a built version "
                        "can be opened right away."):
                    self.app.build(rv.name, result)
            else:
                messagebox.showwarning("CrashOut Hub",
                                       f"{rv.name} was downloaded, but neither Editor.exe "
                                       f"nor {BUILD_SCRIPT} was found in it.")

        self.app.run_task(f"Downloading {rv.name}...", task, done)
