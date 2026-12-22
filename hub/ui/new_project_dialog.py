"""Dialog for creating a new project."""

import os
from tkinter import filedialog, messagebox

import customtkinter as ctk

from .. import theme
from ..config import DEFAULT_PROJECTS_DIR
from ..utils import sanitize_name

NONE_INSTALLED = "(none installed)"


class NewProjectDialog(ctk.CTkToplevel):
    def __init__(self, master, installed_versions, on_create):
        super().__init__(master)
        self.title("New Project")
        self.geometry("540x340")
        self.resizable(False, False)
        self.transient(master)
        theme.set_window_icon(self, delayed=True)
        self.on_create = on_create

        self.grid_columnconfigure(1, weight=1)
        pad = {"padx": 16, "pady": 8}

        ctk.CTkLabel(self, text="Create a new project", font=theme.font(18, "bold")).grid(
            row=0, column=0, columnspan=3, sticky="w", padx=16, pady=(18, 8))

        ctk.CTkLabel(self, text="Project name").grid(row=1, column=0, sticky="w", **pad)
        self.name_entry = ctk.CTkEntry(self, placeholder_text="MyGame")
        self.name_entry.grid(row=1, column=1, columnspan=2, sticky="ew", **pad)

        ctk.CTkLabel(self, text="Engine version").grid(row=2, column=0, sticky="w", **pad)
        names = [v["name"] for v in installed_versions]
        self.version_var = ctk.StringVar(value=names[0] if names else NONE_INSTALLED)
        ctk.CTkOptionMenu(self, values=names or [NONE_INSTALLED],
                          variable=self.version_var).grid(
            row=2, column=1, columnspan=2, sticky="ew", **pad)

        ctk.CTkLabel(self, text="Location").grid(row=3, column=0, sticky="w", **pad)
        self.location_entry = ctk.CTkEntry(self)
        self.location_entry.insert(0, DEFAULT_PROJECTS_DIR)
        self.location_entry.grid(row=3, column=1, sticky="ew", padx=(16, 4), pady=8)
        theme.secondary_button(self, "Browse...", self._browse).grid(
            row=3, column=2, padx=(4, 16), pady=8)

        self.preview = theme.muted_label(self, "", wraplength=500, justify="left")
        self.preview.grid(row=4, column=0, columnspan=3, sticky="ew", padx=16, pady=(0, 8))

        btns = ctk.CTkFrame(self, fg_color="transparent")
        btns.grid(row=5, column=0, columnspan=3, sticky="e", padx=16, pady=(10, 16))
        theme.secondary_button(btns, "Cancel", self.destroy, width=100).pack(
            side="right", padx=(8, 0))
        theme.primary_button(btns, "Create", self._create).pack(side="right")

        self.name_entry.bind("<KeyRelease>", lambda e: self._update_preview())
        self.location_entry.bind("<KeyRelease>", lambda e: self._update_preview())
        self.bind("<Return>", lambda e: self._create())
        self.bind("<Escape>", lambda e: self.destroy())
        self._update_preview()
        self.after(100, self._focus)

    def _focus(self):
        self.grab_set()
        self.lift()
        self.name_entry.focus_set()

    def _browse(self):
        folder = filedialog.askdirectory(parent=self, title="Choose project location")
        if folder:
            self.location_entry.delete(0, "end")
            self.location_entry.insert(0, os.path.normpath(folder))
            self._update_preview()

    def _project_path(self):
        name = sanitize_name(self.name_entry.get().strip() or "MyGame")
        return os.path.join(self.location_entry.get().strip(), name)

    def _update_preview(self):
        self.preview.configure(text=f"Project will be created at:\n{self._project_path()}")

    def _create(self):
        name = self.name_entry.get().strip()
        version = self.version_var.get()
        location = self.location_entry.get().strip()
        if not name:
            messagebox.showwarning("New Project", "Please enter a project name.", parent=self)
            return
        if version == NONE_INSTALLED:
            messagebox.showwarning("New Project",
                                   "No engine version installed. Download one first.",
                                   parent=self)
            return
        if not location:
            messagebox.showwarning("New Project", "Please choose a location.", parent=self)
            return
        path = self._project_path()
        if os.path.exists(path) and os.listdir(path):
            messagebox.showerror("New Project",
                                 f"The folder already exists and is not empty:\n{path}",
                                 parent=self)
            return
        self.destroy()
        self.on_create(name, version, path)
