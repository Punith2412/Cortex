import tkinter as tk
from tkinter import messagebox
import os, shutil
from pathlib import Path
from datetime import datetime
from config import *

def _human_size(b):
    for unit in ("B","KB","MB","GB"):
        if b < 1024: return f"{b:.0f} {unit}"
        b /= 1024
    return f"{b:.1f} TB"

class FileManager(tk.Frame):
    def __init__(self, parent):
        super().__init__(parent, bg=BG)
        self.current_path = Path.home()
        self.selected     = None
        self._build()
        self.load(self.current_path)

    def _build(self):
        # ── Path / toolbar ────────────────────────────────────────────────────
        bar = tk.Frame(self, bg=BG2, height=42)
        bar.pack(fill="x")
        bar.pack_propagate(False)

        nav_btns = [("←", self._go_up), ("⌂", lambda: self.load(Path.home())),
                    ("🖥", lambda: self.load(Path.home()/"Desktop"))]
        for sym, cmd in nav_btns:
            tk.Button(bar, text=sym, bg=BG2, fg=TEXT2, relief="flat",
                      font=(FONT_MAIN, 13), cursor="hand2",
                      activebackground=BG3, command=cmd
                      ).pack(side="left", padx=4, pady=6, ipadx=4)

        tk.Frame(bar, bg=BORDER, width=1, height=20).pack(side="left", padx=6, pady=10)

        self.path_lbl = tk.Label(bar, text="~", bg=BG2, fg=TEXT3,
                                  font=("Consolas", 10))
        self.path_lbl.pack(side="left", padx=4)

        # search on right
        self.search_var = tk.StringVar()
        self.search_var.trace("w", lambda *a: self._filter())
        tk.Frame(bar, bg=BORDER, width=1, height=20).pack(side="right", padx=6, pady=10)
        search_e = tk.Entry(bar, textvariable=self.search_var, bg=BG3, fg=TEXT,
                             insertbackground=ACCENT, relief="flat",
                             font=(FONT_MAIN, 10), width=18)
        search_e.pack(side="right", padx=8, pady=8, ipady=4)
        tk.Label(bar, text="🔍", bg=BG2, fg=TEXT3,
                 font=(FONT_MAIN, 11)).pack(side="right")

        tk.Frame(self, bg=BORDER, height=1).pack(fill="x")

        # ── Column headers ────────────────────────────────────────────────────
        headers = tk.Frame(self, bg=BG3, height=24)
        headers.pack(fill="x")
        headers.pack_propagate(False)
        for text, w in [("  Name", 0), ("Type", 60), ("Size", 80), ("Modified", 140)]:
            anchor = "w"
            exp = (text == "  Name")
            lbl = tk.Label(headers, text=text, bg=BG3, fg=TEXT3,
                           font=(FONT_MAIN, 9), anchor="w")
            if exp:
                lbl.pack(side="left", fill="x", expand=True, padx=4)
            else:
                lbl.pack(side="right", padx=4)
                tk.Frame(headers, bg=BORDER, width=1).pack(side="right", fill="y")

        # ── File list ─────────────────────────────────────────────────────────
        list_frame = tk.Frame(self, bg=BG)
        list_frame.pack(fill="both", expand=True)

        scroll = tk.Scrollbar(list_frame, bg=BG2, troughcolor=BG,
                               relief="flat", width=10)
        scroll.pack(side="right", fill="y")

        self.listbox = tk.Listbox(list_frame, bg=BG, fg=TEXT, relief="flat",
                                   font=("Consolas", 11), selectbackground=BG3,
                                   selectforeground=ACCENT, borderwidth=0,
                                   highlightthickness=0, activestyle="none",
                                   yscrollcommand=scroll.set)
        scroll.configure(command=self.listbox.yview)
        self.listbox.pack(fill="both", expand=True, padx=0)
        self.listbox.bind("<Double-Button-1>", self._on_double)
        self.listbox.bind("<<ListboxSelect>>",  self._on_select)

        # ── Action bar ────────────────────────────────────────────────────────
        tk.Frame(self, bg=BORDER, height=1).pack(fill="x")
        act = tk.Frame(self, bg=BG2, height=36)
        act.pack(fill="x")
        act.pack_propagate(False)

        self.sel_lbl = tk.Label(act, text="No file selected", bg=BG2, fg=TEXT3,
                                 font=(FONT_MAIN, 9))
        self.sel_lbl.pack(side="left", padx=12)

        for lbl, cmd, color in [
            ("Delete", self._delete, ERROR),
            ("Rename", self._rename, TEXT3),
            ("Copy Path", self._copy_path, TEXT3),
        ]:
            tk.Button(act, text=lbl, bg=BG2, fg=color, relief="flat",
                      font=(FONT_MAIN, 10), cursor="hand2",
                      activebackground=BG3,
                      command=cmd).pack(side="right", padx=4, pady=5, ipadx=8)

        # ── Status bar ────────────────────────────────────────────────────────
        self.status_lbl = tk.Label(self, text="", bg=BG2, fg=TEXT3,
                                    font=(FONT_MAIN, 8), anchor="w")
        self.status_lbl.pack(fill="x", padx=10)

        # store raw entries for filtering
        self._entries = []

    def load(self, path):
        self.current_path = Path(path)
        self.path_lbl.configure(text=str(self.current_path))
        self.listbox.delete(0, "end")
        self._entries = []
        try:
            entries = sorted(self.current_path.iterdir(),
                             key=lambda x: (x.is_file(), x.name.lower()))
            for e in entries:
                self._entries.append(e)

            self._render_entries(self._entries)
            self.status_lbl.configure(
                text=f"{len(entries)} items  ·  {str(self.current_path)}")
        except PermissionError:
            self.listbox.insert("end", "  ⚠  Permission denied")

    def _render_entries(self, entries):
        self.listbox.delete(0, "end")
        for e in entries:
            icon = "📁" if e.is_dir() else self._file_icon(e.suffix)
            try:
                size = "" if e.is_dir() else _human_size(e.stat().st_size)
                mtime = datetime.fromtimestamp(e.stat().st_mtime).strftime("%b %d, %Y")
            except:
                size = mtime = ""
            line = f"  {icon}  {e.name:<50}  {e.suffix or 'folder':<8}  {size:<10}  {mtime}"
            self.listbox.insert("end", line)

    def _filter(self):
        q = self.search_var.get().lower()
        if not q:
            self._render_entries(self._entries)
        else:
            self._render_entries([e for e in self._entries if q in e.name.lower()])

    def _file_icon(self, ext):
        icons = {".py":"🐍", ".txt":"📄", ".md":"📝", ".pdf":"📕",
                 ".jpg":"🖼", ".png":"🖼", ".mp3":"🎵", ".mp4":"🎬",
                 ".zip":"📦", ".exe":"⚙", ".html":"🌐", ".json":"{ }",
                 ".csv":"📊", ".docx":"📘", ".xlsx":"📗"}
        return icons.get(ext.lower(), "📄")

    def _go_up(self): self.load(self.current_path.parent)

    def _on_select(self, e):
        sel = self.listbox.curselection()
        if not sel: return
        idx  = sel[0]
        if idx >= len(self._entries): return
        entry = self._entries[idx]
        self.selected = entry
        try:
            size = _human_size(entry.stat().st_size) if entry.is_file() else "—"
        except: size = "—"
        self.sel_lbl.configure(text=f"{entry.name}  ·  {size}", fg=TEXT2)

    def _on_double(self, e):
        if not self.selected: return
        if self.selected.is_dir():
            self.load(self.selected)
        else:
            try: os.startfile(str(self.selected))
            except: pass

    def _get_sel(self):
        return self.selected

    def _delete(self):
        p = self._get_sel()
        if not p: return
        if messagebox.askyesno("Confirm Delete", f"Delete '{p.name}'?"):
            try:
                if p.is_dir(): shutil.rmtree(p)
                else: p.unlink()
                self.load(self.current_path)
            except Exception as e:
                messagebox.showerror("Error", str(e))

    def _rename(self):
        p = self._get_sel()
        if not p: return
        popup = tk.Toplevel()
        popup.title("Rename")
        popup.configure(bg=BG)
        popup.geometry("320x110")
        popup.resizable(False, False)
        tk.Label(popup, text="New name:", bg=BG, fg=TEXT2,
                 font=(FONT_MAIN, 11)).pack(pady=(14,4))
        entry = tk.Entry(popup, bg=BG3, fg=TEXT, insertbackground=ACCENT,
                         font=("Consolas", 11), relief="flat")
        entry.insert(0, p.name)
        entry.pack(fill="x", padx=14, ipady=5)
        entry.select_range(0, "end")
        def do():
            p.rename(p.parent / entry.get())
            self.load(self.current_path)
            popup.destroy()
        tk.Button(popup, text="Rename", bg=ACCENT2, fg="white",
                  relief="flat", command=do, cursor="hand2"
                  ).pack(pady=10, ipadx=16, ipady=4)
        entry.bind("<Return>", lambda e: do())

    def _copy_path(self):
        p = self._get_sel()
        if not p: return
        try:
            import pyperclip
            pyperclip.copy(str(p))
        except: pass
