import tkinter as tk
from tkinter import scrolledtext
import webbrowser
from config import *

class Browser(tk.Frame):
    def __init__(self, parent):
        super().__init__(parent, bg=BG)
        self.current_url = ""
        self._build()

    def _build(self):
        # ── URL bar ──────────────────────────────────────────────────────────
        bar = tk.Frame(self, bg=BG2, height=44)
        bar.pack(fill="x")
        bar.pack_propagate(False)

        # back/forward buttons (cosmetic)
        for sym in ("‹", "›", "⟳"):
            tk.Label(bar, text=sym, bg=BG2, fg=TEXT3,
                     font=(FONT_MAIN, 14), cursor="hand2",
                     padx=4).pack(side="left", padx=(6, 0), pady=6)

        tk.Frame(bar, bg=BORDER, width=1, height=24).pack(side="left", padx=8, pady=10)

        # lock icon + url entry
        lock = tk.Label(bar, text="🔒", bg=BG2, fg=TEXT3, font=(FONT_MAIN, 10))
        lock.pack(side="left", padx=(4, 0))

        self.url_var = tk.StringVar()
        entry_wrap = tk.Frame(bar, bg=BORDER2)
        entry_wrap.pack(side="left", fill="x", expand=True, padx=8, pady=8)
        entry_inner = tk.Frame(entry_wrap, bg=BG3)
        entry_inner.pack(fill="both", padx=1, pady=1)

        self.url_entry = tk.Entry(entry_inner, textvariable=self.url_var,
                                   bg=BG3, fg=TEXT, insertbackground=ACCENT,
                                   relief="flat", font=("Consolas", 11), bd=0)
        self.url_entry.pack(fill="x", ipady=5, padx=8)
        self.url_entry.bind("<Return>", lambda ev: self.load(self.url_var.get()))
        self.url_entry.bind("<FocusIn>",  lambda e: self.url_entry.select_range(0, "end"))

        go_btn = tk.Button(bar, text=" Go ", bg=ACCENT2, fg="white",
                           relief="flat", font=(FONT_MAIN, 10, "bold"),
                           cursor="hand2", activebackground=ACCENT,
                           command=lambda: self.load(self.url_var.get()))
        go_btn.pack(side="right", padx=8, pady=8)

        # ── Bookmarks bar ─────────────────────────────────────────────────────
        bm_bar = tk.Frame(self, bg=BG2, height=30)
        bm_bar.pack(fill="x")
        bm_bar.pack_propagate(False)
        tk.Frame(bm_bar, bg=BORDER, height=1).pack(fill="x", side="top")

        bookmarks = [("🔴 YouTube", "youtube.com"), ("📘 GitHub", "github.com"),
                     ("🔍 Google", "google.com"), ("🐍 PyPI", "pypi.org"),
                     ("📰 Hacker News", "news.ycombinator.com")]
        for label, url in bookmarks:
            tk.Label(bm_bar, text=label, bg=BG2, fg=TEXT3,
                     font=(FONT_MAIN, 9), cursor="hand2", padx=6
                     ).pack(side="left", pady=5)

        # ── Status bar ────────────────────────────────────────────────────────
        self.status = tk.Label(self, text="Ready", bg=BG2, fg=TEXT3,
                               font=(FONT_MAIN, 9), anchor="w", padx=10)
        self.status.pack(fill="x")
        tk.Frame(self, bg=BORDER, height=1).pack(fill="x")

        # ── Content area ──────────────────────────────────────────────────────
        self.log = scrolledtext.ScrolledText(
            self, bg=BG, fg=TEXT2, relief="flat",
            font=("Consolas", 12), wrap="word",
            padx=24, pady=18, state="disabled",
            selectbackground=ACCENT2, selectforeground="white")
        self.log.pack(fill="both", expand=True)

        self._write(
            "Mini OS Browser\n"
            "─────────────────────────────────────────────────\n\n"
            "Type a URL above and press Go, or use agent commands:\n\n"
            "  • open youtube\n"
            "  • open google and search python\n"
            "  • open github\n"
            "  • browse to any website\n\n"
            "Bookmarks are shown in the bar above."
        )

    def load(self, url: str):
        if not url: return
        if not url.startswith("http"):
            url = "https://" + url
        self.current_url = url
        self.url_var.set(url)
        webbrowser.open(url)
        self.status.configure(text=f"Opened: {url}", fg=SUCCESS)
        self._write(f"✓  Opened in system browser:\n\n{url}")

    def _write(self, text):
        self.log.configure(state="normal")
        self.log.delete("1.0", "end")
        self.log.insert("1.0", text)
        self.log.configure(state="disabled")
