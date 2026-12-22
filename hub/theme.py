"""CrashOut color scheme (matched to the editor's dark gray UI) and widget helpers."""

import os

import customtkinter as ctk

from .config import LOGO_ICO

# ------------------------------------------------------------------- palette
BG = "#1B1B1B"             # window / outer chrome (matches editor menu & gaps)
SURFACE = "#252525"        # main panels & sidebar (matches Hierarchy / Console)
CARD = "#2D2D2D"           # list rows / elevated controls
CARD_BORDER = "#383838"    # subtle panel/card outlines
ACCENT = "#3E3E3E"         # buttons & active tab (matches editor buttons)
ACCENT_HOVER = "#494949"   # button hover
ACCENT_BRIGHT = "#7A7A7A"  # progress bars, highlights
TEXT = "#E0E0E0"
TEXT_MUTED = "#8A8A8A"
DANGER = "#6A3232"
DANGER_HOVER = "#823D3D"
SUCCESS = "#6FCF8A"
ERROR = "#E57373"
CONSOLE_BG = "#161616"     # matches editor console background

# widget key -> {property: color}
_OVERRIDES = {
    "CTk": {"fg_color": BG},
    "CTkToplevel": {"fg_color": BG},
    "CTkFrame": {"fg_color": SURFACE, "top_fg_color": CARD, "border_color": CARD_BORDER},
    "CTkButton": {"fg_color": ACCENT, "hover_color": ACCENT_HOVER, "border_color": CARD_BORDER,
                  "text_color": TEXT, "text_color_disabled": TEXT_MUTED},
    "CTkLabel": {"text_color": TEXT},
    "CTkEntry": {"fg_color": CARD, "border_color": CARD_BORDER, "text_color": TEXT,
                 "placeholder_text_color": TEXT_MUTED},
    "CTkProgressBar": {"fg_color": CARD_BORDER, "progress_color": ACCENT_BRIGHT,
                       "border_color": CARD_BORDER},
    "CTkOptionMenu": {"fg_color": ACCENT, "button_color": ACCENT_HOVER,
                      "button_hover_color": ACCENT_BRIGHT, "text_color": TEXT},
    "DropdownMenu": {"fg_color": CARD, "hover_color": ACCENT, "text_color": TEXT},
    "CTkScrollbar": {"button_color": ACCENT, "button_hover_color": ACCENT_HOVER},
    "CTkScrollableFrame": {"label_fg_color": CARD},
    "CTkTextbox": {"fg_color": CONSOLE_BG, "border_color": CARD_BORDER, "text_color": TEXT,
                   "scrollbar_button_color": ACCENT,
                   "scrollbar_button_hover_color": ACCENT_HOVER},
}


def apply_theme():
    """Load the built-in theme and recolor it with the CrashOut palette.

    Must be called before any widget is created.
    """
    ctk.set_appearance_mode("dark")
    ctk.set_default_color_theme("blue")
    theme = ctk.ThemeManager.theme
    for widget, props in _OVERRIDES.items():
        section = theme.get(widget)
        if section is None:
            continue
        for key, color in props.items():
            if key in section:
                section[key] = [color, color]


def set_window_icon(window, delayed=False):
    """Use the CrashOut logo as window icon.

    CTkToplevel sets its own icon ~200 ms after creation, so dialogs need delayed=True.
    """
    if not os.path.isfile(LOGO_ICO):
        return

    def apply():
        try:
            window.iconbitmap(LOGO_ICO)
        except Exception:  # noqa: BLE001 - icon is cosmetic only
            pass

    if delayed:
        window.after(250, apply)
    else:
        apply()


# ------------------------------------------------------------------- fonts
def font(size=13, weight="normal"):
    return ctk.CTkFont(size=size, weight=weight)


def title_font():
    return ctk.CTkFont(size=24, weight="bold")


def heading_font():
    return ctk.CTkFont(size=16, weight="bold")


# ----------------------------------------------------------------- widgets
def primary_button(master, text, command=None, width=120, **kw):
    return ctk.CTkButton(master, text=text, command=command, width=width,
                         fg_color=ACCENT, hover_color=ACCENT_HOVER, **kw)


def secondary_button(master, text, command=None, width=90, **kw):
    return ctk.CTkButton(master, text=text, command=command, width=width,
                         fg_color="transparent", hover_color=CARD_BORDER,
                         border_width=1, border_color=ACCENT, **kw)


def danger_button(master, text, command=None, width=80, **kw):
    return ctk.CTkButton(master, text=text, command=command, width=width,
                         fg_color=DANGER, hover_color=DANGER_HOVER, **kw)


def card(master):
    return ctk.CTkFrame(master, fg_color=CARD, border_width=1, border_color=CARD_BORDER,
                        corner_radius=8)


def muted_label(master, text, **kw):
    return ctk.CTkLabel(master, text=text, text_color=TEXT_MUTED, anchor="w", **kw)


def scroll_list(master, **kw):
    frame = ctk.CTkScrollableFrame(master, fg_color=SURFACE, corner_radius=10, **kw)
    frame.grid_columnconfigure(0, weight=1)
    return frame


def clear(frame):
    for w in frame.winfo_children():
        w.destroy()


def empty_message(frame, text, color=TEXT_MUTED, pady=20):
    ctk.CTkLabel(frame, text=text, text_color=color, font=font(14)).grid(
        row=0, column=0, pady=pady)
