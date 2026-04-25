import tkinter as tk
from tkinter import ttk


class ThemeManager:
    current_theme = "light"

    THEMES = {
        "light": {
            "bg": "#f6f8fb",
            "panel": "#ffffff",
            "panel_alt": "#eef2f7",
            "text": "#111827",
            "muted": "#6b7280",
            "border": "#d0d7de",
            "accent": "#3b82f6",
            "accent_active": "#2563eb",
            "list_bg": "#ffffff",
            "list_fg": "#111827",
            "select_bg": "#dbeafe",
            "select_fg": "#111827",
            "entry_bg": "#ffffff",
            "entry_fg": "#111827",
        },
        "dark": {
            "bg": "#111827",
            "panel": "#1f2937",
            "panel_alt": "#0f172a",
            "text": "#f9fafb",
            "muted": "#9ca3af",
            "border": "#374151",
            "accent": "#3b82f6",
            "accent_active": "#60a5fa",
            "list_bg": "#1f2937",
            "list_fg": "#f9fafb",
            "select_bg": "#2563eb",
            "select_fg": "#ffffff",
            "entry_bg": "#1f2937",
            "entry_fg": "#f9fafb",
        },
    }

    @classmethod
    def toggle_theme(cls):
        cls.current_theme = "dark" if cls.current_theme == "light" else "light"

    @classmethod
    def get_colors(cls):
        return cls.THEMES[cls.current_theme]

    @classmethod
    def apply_ttk_style(cls, window):
        c = cls.get_colors()
        style = ttk.Style(window)
        style.theme_use("clam")

        style.configure("TFrame", background=c["bg"])
        style.configure("TLabel", background=c["bg"], foreground=c["text"], font=("Segoe UI", 10))
        style.configure("Title.TLabel", background=c["bg"], foreground=c["text"], font=("Segoe UI Semibold", 18))
        style.configure("Muted.TLabel", background=c["bg"], foreground=c["muted"], font=("Segoe UI", 10))
        style.configure("Status.TLabel", background=c["panel_alt"], foreground=c["text"], font=("Segoe UI", 9), padding=(10, 8))
        style.configure("CardType.TLabel", background=c["panel"], foreground=c["accent"], font=("Segoe UI Semibold", 12))
        style.configure("CardText.TLabel", background=c["panel"], foreground=c["text"], font=("Segoe UI", 20))

        style.configure("TButton", font=("Segoe UI", 10), padding=(10, 8))
        style.configure("Accent.TButton", font=("Segoe UI Semibold", 10), padding=(10, 8))
        style.map(
            "Accent.TButton",
            background=[("active", c["accent_active"]), ("!disabled", c["accent"])],
            foreground=[("!disabled", "#ffffff")]
        )

        style.configure("TLabelframe", background=c["bg"], bordercolor=c["border"])
        style.configure("TLabelframe.Label", background=c["bg"], foreground=c["text"], font=("Segoe UI Semibold", 10))

        style.configure(
            "TEntry",
            fieldbackground=c["entry_bg"],
            foreground=c["entry_fg"],
            bordercolor=c["border"],
            lightcolor=c["border"],
            darkcolor=c["border"],
            insertcolor=c["text"]
        )

    @classmethod
    def style_listbox(cls, listbox: tk.Listbox):
        c = cls.get_colors()
        listbox.configure(
            bg=c["list_bg"],
            fg=c["list_fg"],
            selectbackground=c["select_bg"],
            selectforeground=c["select_fg"],
            highlightbackground=c["border"],
            highlightcolor=c["accent"],
            relief="flat",
            bd=0
        )

    @classmethod
    def style_tk_frame(cls, frame: tk.Widget):
        c = cls.get_colors()
        frame.configure(bg=c["panel"])

    @classmethod
    def style_tk_window(cls, window: tk.Widget):
        c = cls.get_colors()
        window.configure(bg=c["bg"])