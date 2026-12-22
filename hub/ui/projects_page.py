"""The "Projects" page: list, create, open, build and remove projects."""

import os
import shutil
import subprocess
from tkinter import filedialog, messagebox

import customtkinter as ctk

from .. import theme
from ..config import BUILD_SCRIPT, EDITOR_RELATIVE_PATH
from ..projects import (copy_version_to_project, load_projects, make_project_entry,
                        read_project_version, save_projects)
from ..utils import find_build_script, find_editor, now_str, open_in_explorer
from ..versions import list_installed_versions
from .new_project_dialog import NewProjectDialog


class ProjectsPage(ctk.CTkFrame):
    def __init__(self, master, app):
        super().__init__(master, fg_color="transparent")
        self.app = app
        self.projects = load_projects()

        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=1)

        header = ctk.CTkFrame(self, fg_color="transparent")
        header.grid(row=0, column=0, sticky="ew", padx=24, pady=(22, 12))
        ctk.CTkLabel(header, text="Projects", font=theme.title_font()).pack(side="left")
        theme.primary_button(header, "+ New Project", self.new_project, width=140).pack(
            side="right")
        theme.secondary_button(header, "Add Existing", self.add_existing, width=120).pack(
            side="right", padx=8)

        self.list = theme.scroll_list(self)
        self.list.grid(row=1, column=0, sticky="nsew", padx=24, pady=(0, 14))

    # --------------------------------------------------------------- render
    def refresh(self):
        theme.clear(self.list)
        if not self.projects:
            theme.empty_message(self.list,
                                "No projects yet.\nClick \"+ New Project\" to create one.",
                                pady=60)
            return
        projects = sorted(self.projects, key=lambda p: p.get("last_opened") or
                          p.get("created") or "", reverse=True)
        for i, p in enumerate(projects):
            self._project_row(i, p)

    def _project_row(self, i, p):
        exists = os.path.isdir(p["path"])
        state = "normal" if exists else "disabled"
        row = theme.card(self.list)
        row.grid(row=i, column=0, sticky="ew", pady=5, padx=4)
        row.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(row, text=p["name"] + ("" if exists else "   (missing)"), anchor="w",
                     text_color=theme.TEXT if exists else theme.ERROR,
                     font=theme.heading_font()).grid(
            row=0, column=0, sticky="w", padx=14, pady=(10, 0))
        theme.muted_label(row, p["path"]).grid(row=1, column=0, sticky="w", padx=14)
        info = f"Engine: {p.get('version', '?')}"
        if p.get("last_opened"):
            info += f"   |   Last opened: {p['last_opened']}"
        elif p.get("created"):
            info += f"   |   Created: {p['created']}"
        theme.muted_label(row, info).grid(row=2, column=0, sticky="w", padx=14, pady=(0, 10))

        if exists and find_build_script(p["path"]):
            built = find_editor(p["path"]) is not None
            theme.secondary_button(row, "Rebuild" if built else "Build",
                                   lambda: self.app.build(p["name"], p["path"]),
                                   width=80).grid(row=0, column=1, rowspan=3, padx=4)
        theme.primary_button(row, "Open", lambda: self.open_project(p), width=90,
                             state=state).grid(row=0, column=2, rowspan=3, padx=4)
        theme.secondary_button(row, "Show", lambda: open_in_explorer(p["path"]), width=70,
                               state=state).grid(row=0, column=3, rowspan=3, padx=4)
        theme.danger_button(row, "Remove", lambda: self.remove_project(p)).grid(
            row=0, column=4, rowspan=3, padx=(4, 14))

    # -------------------------------------------------------------- actions
    def _save(self):
        save_projects(self.projects)
        self.refresh()

    def new_project(self):
        installed = list_installed_versions()
        if not installed:
            if messagebox.askyesno("New Project",
                                   "You don't have any engine versions installed.\n"
                                   "Go to Engine Versions to download one?"):
                self.app.show_page("versions")
            return
        NewProjectDialog(self, installed,
                         lambda n, v, p: self.create_project(installed, n, v, p))

    def create_project(self, installed, name, version_name, path):
        version = next((v for v in installed if v["name"] == version_name), None)
        if version is None:
            messagebox.showerror("New Project", f"Version '{version_name}' not found.")
            return

        def done(_result, error):
            if error:
                return
            self.projects.append(make_project_entry(name, path, version["name"]))
            self._save()
            self.app.set_status(f"Created project '{name}'")
            if find_editor(path) is None and find_build_script(path):
                if messagebox.askyesno("New Project",
                                       f"Project '{name}' was created but the engine is not "
                                       f"built yet.\n\nBuild it now with {BUILD_SCRIPT}?"):
                    self.app.build(name, path)

        self.app.run_task(f"Creating project '{name}' (copying {version_name})...",
                          lambda: copy_version_to_project(version, name, path), done)

    def add_existing(self):
        folder = filedialog.askdirectory(title="Choose an existing project folder")
        if not folder:
            return
        folder = os.path.normpath(folder)
        if any(os.path.normcase(p["path"]) == os.path.normcase(folder) for p in self.projects):
            messagebox.showinfo("Add Existing", "That project is already in the list.")
            return
        if find_editor(folder) is None and find_build_script(folder) is None:
            if not messagebox.askyesno(
                    "Add Existing",
                    f"No {EDITOR_RELATIVE_PATH} or {BUILD_SCRIPT} was found in that "
                    "folder.\nAdd it anyway?"):
                return
        self.projects.append(make_project_entry(os.path.basename(folder), folder,
                                                read_project_version(folder)))
        self._save()

    def open_project(self, p):
        editor = find_editor(p["path"])
        if editor is None:
            if find_build_script(p["path"]):
                if messagebox.askyesno(
                        "Open Project",
                        f"'{p['name']}' has not been built yet.\n\n"
                        f"Build it now with {BUILD_SCRIPT}? The editor will open "
                        "when the build succeeds."):
                    self.app.build(p["name"], p["path"], lambda: self.open_project(p))
            else:
                messagebox.showerror("Open Project", "Editor not found:\n"
                                     f"{os.path.join(p['path'], EDITOR_RELATIVE_PATH)}")
            return
        try:
            subprocess.Popen([editor], cwd=os.path.dirname(editor))
        except OSError as exc:
            messagebox.showerror("Open Project", f"Could not start the editor:\n{exc}")
            return
        p["last_opened"] = now_str()
        self._save()
        self.app.set_status(f"Opened '{p['name']}'")

    def remove_project(self, p):
        answer = messagebox.askyesnocancel(
            "Remove project",
            f"Remove '{p['name']}' from the list?\n\n"
            "Yes = remove from list only\n"
            "No = remove from list AND delete the folder from disk\n"
            "Cancel = do nothing")
        if answer is None:
            return
        if answer is False and os.path.isdir(p["path"]):
            if not messagebox.askyesno("Delete project",
                                       f"Permanently delete this folder?\n{p['path']}"):
                return
            self.projects.remove(p)
            self._save()
            self.app.run_task(f"Deleting {p['name']}...",
                              lambda: shutil.rmtree(p["path"]))
            return
        self.projects.remove(p)
        self._save()
