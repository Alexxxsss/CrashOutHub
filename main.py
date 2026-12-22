"""CrashOut Hub entry point.

Run with:  python main.py
"""

from hub import theme
from hub.ui.app import CrashOutHub


def main():
    theme.apply_theme()
    app = CrashOutHub()
    app.mainloop()


if __name__ == "__main__":
    main()
