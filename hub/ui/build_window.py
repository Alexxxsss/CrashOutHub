"""Window that runs build_all.bat and streams its output."""

import os
import queue
import subprocess
import threading
from tkinter import messagebox

import customtkinter as ctk

from .. import theme
from ..config import BUILD_ARGS

NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0)


class BuildWindow(ctk.CTkToplevel):
    def __init__(self, master, title, script, on_finished):
        super().__init__(master)
        self.title(f"Building - {title}")
        self.geometry("860x520")
        self.minsize(600, 320)
        theme.set_window_icon(self, delayed=True)

        self.on_finished = on_finished
        self.process = None
        self.lines = queue.Queue()
        self.finished = False

        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=1)

        self.header = ctk.CTkLabel(self, text=f"Building {title} (Release)...",
                                   font=theme.heading_font(), anchor="w")
        self.header.grid(row=0, column=0, sticky="ew", padx=14, pady=(12, 6))

        self.log = ctk.CTkTextbox(self, font=ctk.CTkFont(family="Consolas", size=12),
                                  wrap="none", border_width=1)
        self.log.grid(row=1, column=0, sticky="nsew", padx=14)
        self.log.insert("end", f"> {script} {' '.join(BUILD_ARGS)}\n\n")
        self.log.configure(state="disabled")

        bottom = ctk.CTkFrame(self, fg_color="transparent")
        bottom.grid(row=2, column=0, sticky="ew", padx=14, pady=10)
        bottom.grid_columnconfigure(0, weight=1)
        self.progress = ctk.CTkProgressBar(bottom, mode="indeterminate")
        self.progress.grid(row=0, column=0, sticky="ew", padx=(0, 12))
        self.progress.start()
        self.button = theme.danger_button(bottom, "Cancel", self._cancel_or_close, width=100)
        self.button.grid(row=0, column=1)

        self.protocol("WM_DELETE_WINDOW", self._cancel_or_close)
        self.after(100, self.lift)

        threading.Thread(target=self._run, args=(script,), daemon=True).start()
        self.after(100, self._poll)

    # ---------------------------------------------------------------- worker
    def _run(self, script):
        try:
            self.process = subprocess.Popen(
                ["cmd.exe", "/c", script, *BUILD_ARGS],
                cwd=os.path.dirname(script),
                stdin=subprocess.DEVNULL,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                creationflags=NO_WINDOW,
            )
            for raw in iter(self.process.stdout.readline, b""):
                self.lines.put(raw.decode("utf-8", errors="replace").rstrip("\r\n"))
            code = self.process.wait()
        except OSError as exc:
            self.lines.put(f"[Hub] Could not start build: {exc}")
            code = -1
        self.lines.put(("__done__", code))

    # -------------------------------------------------------------------- UI
    def _poll(self):
        new_text, done_code = [], None
        try:
            while True:
                item = self.lines.get_nowait()
                if isinstance(item, tuple):
                    done_code = item[1]
                else:
                    new_text.append(item)
        except queue.Empty:
            pass
        if new_text:
            self.log.configure(state="normal")
            self.log.insert("end", "\n".join(new_text) + "\n")
            self.log.see("end")
            self.log.configure(state="disabled")
        if done_code is not None:
            self._finish(done_code == 0)
        else:
            self.after(100, self._poll)

    def _finish(self, success):
        self.finished = True
        self.progress.stop()
        self.progress.configure(mode="determinate")
        self.progress.set(1 if success else 0)
        self.header.configure(text="Build succeeded!" if success else "Build failed.",
                              text_color=theme.SUCCESS if success else theme.ERROR)
        self.button.configure(text="Close", fg_color=theme.ACCENT,
                              hover_color=theme.ACCENT_HOVER)
        if self.on_finished:
            self.on_finished(success)

    def _cancel_or_close(self):
        if self.finished:
            self.destroy()
            return
        if not messagebox.askyesno("Cancel build", "Stop the running build?", parent=self):
            return
        if self.process and self.process.poll() is None:
            # Kill cmd.exe and every child process (cmake, ninja, cl...)
            subprocess.call(["taskkill", "/F", "/T", "/PID", str(self.process.pid)],
                            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                            creationflags=NO_WINDOW)
