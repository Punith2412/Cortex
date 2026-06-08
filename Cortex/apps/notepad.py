import tkinter as tk
from tkinter import filedialog, messagebox
from pathlib import Path
import os
from config import *

DESKTOP = os.path.join(os.environ.get("USERPROFILE", os.path.expanduser("~")), "Desktop")

class Notepad(tk.Frame):
    def __init__(self, parent):
        super().__init__(parent, bg=BG)
        self.current_file = None
        self._build()

    def _build(self):
        # ── Toolbar ───────────────────────────────────────────────────────────
        bar = tk.Frame(self, bg=BG2, height=38)
        bar.pack(fill="x")
        bar.pack_propagate(False)

        btn_defs = [("New", self.clear), ("Open", self.open_file),
                    ("Save", self._quick_save), ("Save As", self.save_dialog)]
        for label, cmd in btn_defs:
            b = tk.Button(bar, text=label, bg=BG2, fg=TEXT2, relief="flat",
                          font=(FONT_MAIN, 10), activebackground=BG3,
                          activeforeground=TEXT, command=cmd, cursor="hand2",
                          padx=8)
            b.pack(side="left", pady=5, padx=2)

        tk.Frame(bar, bg=BORDER, width=1, height=18).pack(side="left", padx=6, pady=10)

        # syntax / theme toggles (cosmetic)
        for mode in ("TXT", "PY", "MD"):
            tk.Label(bar, text=mode, bg=BG2, fg=TEXT3,
                     font=(FONT_MAIN, 9), cursor="hand2", padx=6
                     ).pack(side="left", pady=10)

        # right side info
        self.file_label = tk.Label(bar, text="untitled.txt", bg=BG2,
                                    fg=TEXT3, font=("Consolas", 9))
        self.file_label.pack(side="right", padx=12)

        self.word_count = tk.Label(bar, text="0 words · 0 lines", bg=BG2,
                                    fg=TEXT3, font=(FONT_MAIN, 9))
        self.word_count.pack(side="right", padx=12)

        tk.Frame(self, bg=BORDER, height=1).pack(fill="x")

        # ── Editor area ───────────────────────────────────────────────────────
        editor = tk.Frame(self, bg=BG)
        editor.pack(fill="both", expand=True)

        # line numbers
        self.line_nums = tk.Text(editor, bg=BG2, fg=TEXT3, relief="flat",
                                  font=("Cascadia Code", 12), bd=0,
                                  width=4, padx=6, pady=12,
                                  state="disabled", highlightthickness=0)
        self.line_nums.pack(side="left", fill="y")
        tk.Frame(editor, bg=BORDER, width=1).pack(side="left", fill="y")

        self.text = tk.Text(editor, bg=BG, fg=TEXT, insertbackground=ACCENT,
                             relief="flat", font=("Cascadia Code", 13),
                             wrap="none", padx=16, pady=12,
                             undo=True, selectbackground=ACCENT2,
                             selectforeground="white", highlightthickness=0,
                             tabs="4c")
        scroll_y = tk.Scrollbar(editor, command=self.text.yview, bg=BG2,
                                 troughcolor=BG, relief="flat", width=10)
        scroll_x = tk.Scrollbar(self, orient="horizontal",
                                 command=self.text.xview, bg=BG2,
                                 troughcolor=BG, relief="flat")
        self.text.configure(yscrollcommand=scroll_y.set, xscrollcommand=scroll_x.set)
        scroll_y.pack(side="right", fill="y")
        self.text.pack(fill="both", expand=True)
        scroll_x.pack(fill="x")

        self.text.bind("<KeyRelease>", self._update_info)
        self._update_line_numbers()

        # ── Status bar ────────────────────────────────────────────────────────
        tk.Frame(self, bg=BORDER, height=1).pack(fill="x")
        status = tk.Frame(self, bg=BG2, height=22)
        status.pack(fill="x")
        status.pack_propagate(False)
        self.cursor_lbl = tk.Label(status, text="Ln 1, Col 1", bg=BG2,
                                    fg=TEXT3, font=(FONT_MAIN, 8))
        self.cursor_lbl.pack(side="right", padx=12)
        tk.Label(status, text="UTF-8", bg=BG2, fg=TEXT3,
                 font=(FONT_MAIN, 8)).pack(side="right", padx=12)

        self.text.bind("<ButtonRelease>", self._update_cursor)
        self.text.bind("<KeyRelease>",    self._update_cursor)

    def _update_info(self, e=None):
        content = self.text.get("1.0", "end-1c")
        words = len(content.split()) if content.strip() else 0
        lines = content.count("\n") + 1
        self.word_count.configure(text=f"{words} words · {lines} lines")
        self._update_line_numbers()

    def _update_cursor(self, e=None):
        idx = self.text.index("insert")
        ln, col = idx.split(".")
        self.cursor_lbl.configure(text=f"Ln {ln}, Col {int(col)+1}")

    def _update_line_numbers(self):
        content = self.text.get("1.0", "end-1c")
        lines   = content.count("\n") + 1
        nums    = "\n".join(str(i) for i in range(1, lines + 1))
        self.line_nums.configure(state="normal")
        self.line_nums.delete("1.0", "end")
        self.line_nums.insert("1.0", nums)
        self.line_nums.configure(state="disabled")

    def write(self, text: str, append: bool = False):
        if append:
            self.text.insert("end", "\n" + text)
        else:
            self.text.delete("1.0", "end")
            self.text.insert("1.0", text)
        self._update_info()

    def clear(self):
        self.text.delete("1.0", "end")
        self.current_file = None
        self.file_label.configure(text="untitled.txt")
        self._update_info()

    def _quick_save(self):
        if self.current_file:
            Path(self.current_file).write_text(
                self.text.get("1.0", "end"), encoding="utf-8")
        else:
            self.save_dialog()

    def save(self, filename: str):
        if os.path.isabs(filename):
            path = Path(filename)
        else:
            path = Path(DESKTOP) / filename
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(self.text.get("1.0", "end"), encoding="utf-8")
        self.current_file = str(path)
        self.file_label.configure(text=path.name)
        return str(path)

    def save_dialog(self):
        path = filedialog.asksaveasfilename(
            initialdir=DESKTOP, defaultextension=".txt",
            filetypes=[("All files", "*.*"), ("Text", "*.txt"), ("Python", "*.py")])
        if path:
            Path(path).write_text(self.text.get("1.0", "end"), encoding="utf-8")
            self.current_file = path
            self.file_label.configure(text=Path(path).name)

    def open_file(self):
        path = filedialog.askopenfilename(
            initialdir=DESKTOP, filetypes=[("All files", "*.*")])
        if path:
            content = Path(path).read_text(encoding="utf-8", errors="ignore")
            self.write(content)
            self.current_file = path
            self.file_label.configure(text=Path(path).name)

    def get_text(self):
        return self.text.get("1.0", "end")
