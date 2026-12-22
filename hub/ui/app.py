"""Main hub window: sidebar, pages, status bar, background tasks and builds."""

import os
import threading
from tkinter import messagebox

import customtkinter as ctk

from .. import theme
from ..config import BUILD_SCRIPT, LOGO_PNG, VERSIONS_DIR
from ..utils import find_build_script, human_size
from .build_window import BuildWindow
from .projects_page import ProjectsPage
from .versions_page import VersionsPage


class CrashOutHub(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title("CrashOut Hub")
        self.geometry("1040x660")
        self.minsize(860, 540)
        theme.set_window_icon(self)

        os.makedirs(VERSIONS_DIR, exist_ok=True)
        self.busy = False
        self._busy_text = ""
        self.build_window = None

        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)

        self._build_sidebar()
        self.pages = {
            "projects": ProjectsPage(self, self),
            "versions": VersionsPage(self, self),
        }
        self._build_statusbar()

        self.show_page("projects")
        self.pages["versions"].refresh_all()

    # ---------------------------------------------------------------- layout
    def _load_sidebar_logo(self):
        """Load the logo with its dark-blue background keyed out so it blends on gray."""
        from PIL import Image
        img = Image.open(LOGO_PNG).convert("RGBA")
        # Background of logo.png is ~(21, 21, 33); letters are ~(62, 62, 86).
        bg_r, bg_g, bg_b = img.getpixel((0, 0))[:3]
        pixels = img.getdata()
        new_pixels = []
        for r, g, b, a in pixels:
            dist = abs(r - bg_r) + abs(g - bg_g) + abs(b - bg_b)
            if dist <= 12:
                new_pixels.append((r, g, b, 0))
            elif dist < 48:
                alpha = int(a * (dist - 12) / 36)
                new_pixels.append((r, g, b, alpha))
            else:
                # Subtle neutral gray shift so the logo matches the dark gray UI
                gray = int(0.299 * r + 0.587 * g + 0.114 * b)
                nr = int(r * 0.2 + gray * 0.8) + 28
                ng = int(g * 0.2 + gray * 0.8) + 28
                nb = int(b * 0.2 + gray * 0.8) + 28
                new_pixels.append((min(nr, 255), min(ng, 255), min(nb, 255), a))
        img.putdata(new_pixels)
        return ctk.CTkImage(img, size=(110, 110))

    def _build_sidebar(self):
        sb = ctk.CTkFrame(self, width=210, corner_radius=0, fg_color=theme.SURFACE)
        sb.grid(row=0, column=0, rowspan=2, sticky="nsw")
        sb.grid_propagate(False)
        ctk.CTkFrame(sb, width=1, corner_radius=0, fg_color=theme.CARD_BORDER).place(
            relx=1.0, rely=0, relheight=1.0, anchor="ne")

        if os.path.isfile(LOGO_PNG):
            logo = self._load_sidebar_logo()
            ctk.CTkLabel(sb, image=logo, text="").pack(pady=(26, 6))
        ctk.CTkLabel(sb, text="CrashOut", font=theme.font(24, "bold")).pack()
        ctk.CTkLabel(sb, text="HUB", text_color=theme.TEXT_MUTED,
                     font=theme.font(12, "bold")).pack(pady=(0, 26))

        self.nav_buttons = {}
        for key, text in (("projects", "Projects"), ("versions", "Engine Versions")):
            b = ctk.CTkButton(sb, text=text, height=40, anchor="w", corner_radius=8,
                              fg_color="transparent", text_color=theme.TEXT,
                              hover_color=theme.CARD_BORDER, font=theme.font(14),
                              command=lambda k=key: self.show_page(k))
            b.pack(fill="x", padx=14, pady=3)
            self.nav_buttons[key] = b

    def _build_statusbar(self):
        bar = ctk.CTkFrame(self, height=36, corner_radius=0, fg_color=theme.SURFACE)
        bar.grid(row=1, column=1, sticky="ew")
        bar.grid_columnconfigure(0, weight=1)
        self.status_label = theme.muted_label(bar, "Ready")
        self.status_label.grid(row=0, column=0, sticky="ew", padx=14, pady=4)
        self.progress = ctk.CTkProgressBar(bar, width=240)
        self.progress.grid(row=0, column=1, padx=14, pady=4)
        self.progress.set(0)
        self.progress.grid_remove()

    def show_page(self, key):
        for k, b in self.nav_buttons.items():
            b.configure(fg_color=theme.ACCENT if k == key else "transparent")
        for page in self.pages.values():
            page.grid_forget()
        self.pages[key].grid(row=0, column=1, sticky="nsew")
        self.pages[key].refresh()

    def refresh_all(self):
        self.pages["projects"].refresh()
        self.pages["versions"].refresh()

    # ---------------------------------------------------------- status/busy
    # These may be called from worker threads, so they hop to the UI thread.
    def set_status(self, text):
        self.after(0, lambda: self.status_label.configure(text=text))

    def set_busy_text(self, text):
        self._busy_text = text

    def set_progress(self, done, total):
        def apply():
            self.progress.grid()
            if total > 0:
                if self.progress.cget("mode") != "determinate":
                    self.progress.stop()
                    self.progress.configure(mode="determinate")
                self.progress.set(min(done / total, 1.0))
                self.status_label.configure(
                    text=f"{self._busy_text}  {human_size(done)} / {human_size(total)}")
            else:
                if self.progress.cget("mode") != "indeterminate":
                    self.progress.configure(mode="indeterminate")
                    self.progress.start()
                self.status_label.configure(
                    text=f"{self._busy_text}  {human_size(done)}" if done else self._busy_text)
        self.after(0, apply)

    def run_task(self, text, func, on_done=None):
        """Run func() in a background thread; on_done(result, error) runs on the UI thread."""
        if self.busy:
            messagebox.showinfo("CrashOut Hub", "Please wait for the current task to finish.")
            return
        self.busy = True
        self._busy_text = text
        self.set_progress(0, 0)

        def worker():
            try:
                result, error = func(), None
            except Exception as exc:  # noqa: BLE001
                result, error = None, exc
            self.after(0, lambda: finish(result, error))

        def finish(result, error):
            self.busy = False
            self.progress.stop()
            self.progress.grid_remove()
            if error:
                self.status_label.configure(text=f"Error: {error}")
                messagebox.showerror("CrashOut Hub", str(error))
            else:
                self.status_label.configure(text="Ready")
            if on_done:
                on_done(result, error)

        threading.Thread(target=worker, daemon=True).start()

    # ----------------------------------------------------------------- build
    def build(self, title, base_path, on_success=None):
        """Run build_all.bat inside base_path (version or project folder)."""
        if self.build_window is not None and self.build_window.winfo_exists() \
                and not self.build_window.finished:
            messagebox.showinfo("Build", "A build is already running.")
            self.build_window.lift()
            return
        script = find_build_script(base_path)
        if not script:
            messagebox.showerror("Build", f"{BUILD_SCRIPT} was not found in:\n{base_path}")
            return

        def finished(success):
            self.set_status(f"Build of '{title}' {'succeeded' if success else 'failed'}")
            self.refresh_all()
            if success and on_success:
                on_success()

        self.set_status(f"Building '{title}'...")
        self.build_window = BuildWindow(self, title, script, finished)
