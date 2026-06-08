import tkinter as tk
from tkinter import ttk, messagebox
import threading, sys, os, time, psutil
from datetime import datetime
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from config import *

# ── lazy app imports so splash can show first ────────────────────────────────
def _import_apps():
    from apps.browser     import Browser
    from apps.notepad     import Notepad
    from apps.calculator  import Calculator
    from apps.filemanager import FileManager
    from agent.brain      import decide
    from agent.executor   import Executor
    return Browser, Notepad, Calculator, FileManager, decide, Executor


# ════════════════════════════════════════════════════════════════════════════
class MiniOS(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title(f"{APP_NAME}  {APP_VERSION}")
        self.state("zoomed")
        self.configure(bg=BG)

        # state
        self.history        = []          # agent history
        self.cmd_history    = []          # typed commands
        self.cmd_hist_idx   = -1
        self.notifications  = []
        self._notif_after   = None
        self.active_app     = "browser"

        Browser, Notepad, Calculator, FileManager, self._decide, Executor = _import_apps()

        self._build_topbar()
        self._build_body(Browser, Notepad, Calculator, FileManager)
        self._build_agent_bar()

        self.executor = Executor(self)
        self.open_app("browser")
        self._tick()
        self._poll_stats()

    # ── TOP BAR ──────────────────────────────────────────────────────────────
    def _build_topbar(self):
        self.topbar = tk.Frame(self, bg=TOPBAR_BG, height=38)
        self.topbar.pack(fill="x", side="top")
        self.topbar.pack_propagate(False)

        # left: logo
        logo_f = tk.Frame(self.topbar, bg=TOPBAR_BG)
        logo_f.pack(side="left", padx=(14, 0))
        tk.Label(logo_f, text="◈", bg=TOPBAR_BG, fg=ACCENT,
                 font=(FONT_MAIN, 14, "bold")).pack(side="left")
        tk.Label(logo_f, text=f"  {APP_NAME}", bg=TOPBAR_BG, fg=TEXT,
                 font=(FONT_MAIN, 12, "bold")).pack(side="left")
        tk.Label(logo_f, text=f" v{APP_VERSION}", bg=TOPBAR_BG, fg=TEXT3,
                 font=(FONT_MAIN, 9)).pack(side="left", pady=(4, 0))

        # right side widgets
        right = tk.Frame(self.topbar, bg=TOPBAR_BG)
        right.pack(side="right", padx=12)

        # clock
        self.clock_lbl = tk.Label(right, text="", bg=TOPBAR_BG, fg=TEXT2,
                                   font=(FONT_MAIN, 11))
        self.clock_lbl.pack(side="right", padx=(10, 0))

        # date
        self.date_lbl = tk.Label(right, text="", bg=TOPBAR_BG, fg=TEXT3,
                                  font=(FONT_MAIN, 9))
        self.date_lbl.pack(side="right", padx=(10, 0))

        # separator
        tk.Frame(right, bg=BORDER, width=1, height=18).pack(side="right", padx=8)

        # notification bell
        self.notif_btn = tk.Label(right, text="🔔", bg=TOPBAR_BG, fg=TEXT3,
                                   font=(FONT_MAIN, 11), cursor="hand2")
        self.notif_btn.pack(side="right", padx=4)
        self.notif_btn.bind("<Button-1>", self._toggle_notif_panel)

        self.notif_badge = tk.Label(right, text="", bg=ERROR, fg="white",
                                     font=(FONT_MAIN, 7, "bold"), width=2)
        self.notif_badge.pack(side="right")
        self.notif_badge.place_forget()

        # separator
        tk.Frame(right, bg=BORDER, width=1, height=18).pack(side="right", padx=8)

        # stats row
        stats_f = tk.Frame(right, bg=TOPBAR_BG)
        stats_f.pack(side="right", padx=4)

        tk.Label(stats_f, text="CPU", bg=TOPBAR_BG, fg=TEXT3,
                 font=(FONT_MAIN, 8)).grid(row=0, column=0, padx=(0,2))
        self.cpu_lbl = tk.Label(stats_f, text="--", bg=TOPBAR_BG, fg=ACCENT,
                                 font=(FONT_MAIN, 9, "bold"), width=4)
        self.cpu_lbl.grid(row=0, column=1)

        tk.Label(stats_f, text="RAM", bg=TOPBAR_BG, fg=TEXT3,
                 font=(FONT_MAIN, 8)).grid(row=0, column=2, padx=(8,2))
        self.ram_lbl = tk.Label(stats_f, text="--", bg=TOPBAR_BG, fg=SUCCESS,
                                 font=(FONT_MAIN, 9, "bold"), width=4)
        self.ram_lbl.grid(row=0, column=3)

        # border bottom
        tk.Frame(self, bg=BORDER, height=1).pack(fill="x")

    # ── BODY ─────────────────────────────────────────────────────────────────
    def _build_body(self, Browser, Notepad, Calculator, FileManager):
        self.body = tk.Frame(self, bg=BG)
        self.body.pack(fill="both", expand=True)

        self._build_sidebar()

        # right column
        self.right_col = tk.Frame(self.body, bg=BG)
        self.right_col.pack(side="right", fill="both", expand=True)

        # thin separator
        tk.Frame(self.body, bg=BORDER, width=1).pack(side="left", fill="y")

        # app container
        self.app_frame = tk.Frame(self.right_col, bg=BG)
        self.app_frame.pack(fill="both", expand=True)

        self.browser     = Browser(self.app_frame)
        self.notepad     = Notepad(self.app_frame)
        self.calculator  = Calculator(self.app_frame)
        self.filemanager = FileManager(self.app_frame)

        self.apps = {
            "browser":    self.browser,
            "notepad":    self.notepad,
            "calculator": self.calculator,
            "files":      self.filemanager,
        }

    # ── SIDEBAR ───────────────────────────────────────────────────────────────
    def _build_sidebar(self):
        self.sidebar = tk.Frame(self.body, bg=SIDEBAR_BG, width=68)
        self.sidebar.pack(side="left", fill="y")
        self.sidebar.pack_propagate(False)

        # top spacer
        tk.Frame(self.sidebar, bg=SIDEBAR_BG, height=10).pack()

        app_defs = [
            ("🌐", "Browser",    "browser"),
            ("📝", "Notepad",    "notepad"),
            ("🧮", "Calc",       "calculator"),
            ("📁", "Files",      "files"),
        ]

        self.sidebar_btns = {}
        for icon, label, key in app_defs:
            btn = self._make_sidebar_btn(icon, label, key)
            self.sidebar_btns[key] = btn

        # bottom: settings + help
        tk.Frame(self.sidebar, bg=SIDEBAR_BG).pack(fill="y", expand=True)
        for icon, tip in [("⚙", "Settings"), ("?", "Help")]:
            f = tk.Frame(self.sidebar, bg=SIDEBAR_BG, cursor="hand2")
            f.pack(fill="x", pady=1)
            tk.Label(f, text=icon, bg=SIDEBAR_BG, fg=TEXT3,
                     font=(FONT_MAIN, 16)).pack(pady=(6, 0))
            tk.Label(f, text=tip, bg=SIDEBAR_BG, fg=TEXT3,
                     font=(FONT_MAIN, 7)).pack(pady=(0, 6))
        tk.Frame(self.sidebar, bg=SIDEBAR_BG, height=8).pack()

    def _make_sidebar_btn(self, icon, label, key):
        f = tk.Frame(self.sidebar, bg=SIDEBAR_BG, cursor="hand2")
        f.pack(fill="x", pady=2)

        indicator = tk.Frame(f, bg=SIDEBAR_BG, width=3, height=36)
        indicator.pack(side="left", fill="y")

        inner = tk.Frame(f, bg=SIDEBAR_BG)
        inner.pack(expand=True, pady=4)

        icon_lbl = tk.Label(inner, text=icon, bg=SIDEBAR_BG, fg=TEXT2,
                             font=(FONT_MAIN, 19))
        icon_lbl.pack()
        text_lbl = tk.Label(inner, text=label, bg=SIDEBAR_BG, fg=TEXT3,
                             font=(FONT_MAIN, 7))
        text_lbl.pack()

        def on_click(e=None, k=key): self.open_app(k)
        def on_enter(e, w=f, i=indicator, il=icon_lbl, tl=text_lbl):
            if self.active_app != key:
                w.configure(bg=BG3); i.configure(bg=ACCENT2)
                il.configure(bg=BG3); tl.configure(bg=BG3)
        def on_leave(e, w=f, i=indicator, il=icon_lbl, tl=text_lbl):
            if self.active_app != key:
                w.configure(bg=SIDEBAR_BG); i.configure(bg=SIDEBAR_BG)
                il.configure(bg=SIDEBAR_BG); tl.configure(bg=SIDEBAR_BG)

        for widget in [f, inner, icon_lbl, text_lbl, indicator]:
            widget.bind("<Button-1>", on_click)
            widget.bind("<Enter>", on_enter)
            widget.bind("<Leave>", on_leave)

        return {"frame": f, "indicator": indicator, "icon": icon_lbl, "text": text_lbl, "inner": inner}

    # ── AGENT BAR ─────────────────────────────────────────────────────────────
    def _build_agent_bar(self):
        tk.Frame(self.right_col, bg=BORDER, height=1).pack(fill="x")
        self.agent_bar = tk.Frame(self.right_col, bg=TOPBAR_BG, height=86)
        self.agent_bar.pack(fill="x", side="bottom")
        self.agent_bar.pack_propagate(False)

        # top info row
        info = tk.Frame(self.agent_bar, bg=TOPBAR_BG)
        info.pack(fill="x", padx=14, pady=(8, 2))

        # agent dot + label
        dot_f = tk.Frame(info, bg=TOPBAR_BG)
        dot_f.pack(side="left")
        self.agent_dot = tk.Label(dot_f, text="●", bg=TOPBAR_BG, fg=SUCCESS,
                                   font=(FONT_MAIN, 9))
        self.agent_dot.pack(side="left")
        tk.Label(dot_f, text="  AI Agent", bg=TOPBAR_BG, fg=TEXT2,
                 font=(FONT_MAIN, 10, "bold")).pack(side="left")

        self.agent_status = tk.Label(info, text="ready", bg=TOPBAR_BG, fg=TEXT3,
                                      font=(FONT_MAIN, 9))
        self.agent_status.pack(side="left", padx=10)

        # right: last action
        self.agent_log = tk.Label(info, text="", bg=TOPBAR_BG, fg=TEXT3,
                                   font=(FONT_MAIN, 9))
        self.agent_log.pack(side="right")

        # input row
        inp = tk.Frame(self.agent_bar, bg=TOPBAR_BG)
        inp.pack(fill="x", padx=14, pady=(0, 10))

        # prompt icon
        tk.Label(inp, text="›", bg=TOPBAR_BG, fg=ACCENT,
                 font=("Consolas", 18, "bold")).pack(side="left", padx=(0, 6))

        # entry with inner frame for border effect
        entry_wrap = tk.Frame(inp, bg=BORDER2, padx=1, pady=1)
        entry_wrap.pack(side="left", fill="x", expand=True, padx=(0, 10))
        entry_inner = tk.Frame(entry_wrap, bg=BG3)
        entry_inner.pack(fill="both")

        self.cmd = tk.Entry(entry_inner, bg=BG3, fg=TEXT,
                            insertbackground=ACCENT, relief="flat",
                            font=("Consolas", 12), bd=0)
        self.cmd.pack(fill="x", ipady=7, padx=10)
        self.cmd.bind("<Return>", lambda e: self._run())
        self.cmd.bind("<Up>",     self._hist_up)
        self.cmd.bind("<Down>",   self._hist_down)
        self.cmd.bind("<Tab>",    self._quick_complete)
        self.cmd.insert(0, "Ask the agent anything…  (↑↓ history, Tab: quick fill)")
        self.cmd.configure(fg=TEXT3)
        self.cmd.bind("<FocusIn>",  self._cmd_focus_in)
        self.cmd.bind("<FocusOut>", self._cmd_focus_out)

        self.run_btn = tk.Button(inp, text="  Run  ", bg=ACCENT2, fg="white",
                                  relief="flat", font=(FONT_MAIN, 11, "bold"),
                                  cursor="hand2", activebackground=ACCENT,
                                  activeforeground="white",
                                  command=self._run, bd=0)
        self.run_btn.pack(side="right", ipady=7)

    def _cmd_focus_in(self, e):
        if self.cmd.get().startswith("Ask the agent"):
            self.cmd.delete(0, "end")
            self.cmd.configure(fg=TEXT)

    def _cmd_focus_out(self, e):
        if not self.cmd.get().strip():
            self.cmd.insert(0, "Ask the agent anything…  (↑↓ history, Tab: quick fill)")
            self.cmd.configure(fg=TEXT3)

    def _hist_up(self, e):
        if not self.cmd_history: return
        self.cmd_hist_idx = min(self.cmd_hist_idx + 1, len(self.cmd_history) - 1)
        self.cmd.delete(0, "end")
        self.cmd.insert(0, self.cmd_history[-(self.cmd_hist_idx + 1)])
        self.cmd.configure(fg=TEXT)

    def _hist_down(self, e):
        if self.cmd_hist_idx <= 0:
            self.cmd_hist_idx = -1
            self.cmd.delete(0, "end")
            return
        self.cmd_hist_idx -= 1
        self.cmd.delete(0, "end")
        self.cmd.insert(0, self.cmd_history[-(self.cmd_hist_idx + 1)])

    QUICK_FILLS = [
        "open youtube", "open google", "open github",
        "calculate ", "search for ", "open notepad",
        "list files on desktop", "open calculator",
    ]

    def _quick_complete(self, e):
        cur = self.cmd.get().lower().strip()
        for suggestion in self.QUICK_FILLS:
            if suggestion.startswith(cur) and cur:
                self.cmd.delete(0, "end")
                self.cmd.insert(0, suggestion)
                self.cmd.configure(fg=TEXT)
                return "break"

    # ── OPEN APP ──────────────────────────────────────────────────────────────
    def open_app(self, name: str):
        self.active_app = name
        for key, widget in self.apps.items():
            widget.pack_forget()
        if name in self.apps:
            self.apps[name].pack(fill="both", expand=True)

        for key, btn in self.sidebar_btns.items():
            if key == name:
                btn["frame"].configure(bg=BG3)
                btn["inner"].configure(bg=BG3)
                btn["icon"].configure(bg=BG3, fg=ACCENT)
                btn["text"].configure(bg=BG3, fg=ACCENT)
                btn["indicator"].configure(bg=ACCENT)
            else:
                btn["frame"].configure(bg=SIDEBAR_BG)
                btn["inner"].configure(bg=SIDEBAR_BG)
                btn["icon"].configure(bg=SIDEBAR_BG, fg=TEXT2)
                btn["text"].configure(bg=SIDEBAR_BG, fg=TEXT3)
                btn["indicator"].configure(bg=SIDEBAR_BG)

    def confirm_delete(self, path: str) -> bool:
        return messagebox.askyesno("Confirm Delete", f"Delete {path}?")

    # ── NOTIFICATIONS ─────────────────────────────────────────────────────────
    def push_notification(self, title: str, msg: str, level: str = "info"):
        ts = datetime.now().strftime("%H:%M")
        color = {"info": ACCENT, "success": SUCCESS, "warning": WARNING, "error": ERROR}.get(level, ACCENT)
        self.notifications.append({"title": title, "msg": msg, "ts": ts, "color": color})
        # flash agent dot
        self.agent_dot.configure(fg=color)
        self.after(2000, lambda: self.agent_dot.configure(fg=SUCCESS))
        # show toast
        self._show_toast(title, msg, color)

    def _show_toast(self, title, msg, color):
        toast = tk.Toplevel(self)
        toast.overrideredirect(True)
        toast.configure(bg=BG3)
        toast.attributes("-topmost", True)
        w, h = 300, 60
        sw = self.winfo_screenwidth()
        sh = self.winfo_screenheight()
        toast.geometry(f"{w}x{h}+{sw - w - 20}+{sh - h - 80}")

        tk.Frame(toast, bg=color, width=3).pack(side="left", fill="y")
        inner = tk.Frame(toast, bg=BG3)
        inner.pack(fill="both", expand=True, padx=10, pady=8)
        tk.Label(inner, text=title, bg=BG3, fg=TEXT,
                 font=(FONT_MAIN, 10, "bold"), anchor="w").pack(fill="x")
        tk.Label(inner, text=msg[:50], bg=BG3, fg=TEXT2,
                 font=(FONT_MAIN, 9), anchor="w").pack(fill="x")

        toast.after(3000, toast.destroy)

    def _toggle_notif_panel(self, e=None):
        pass  # could expand to full panel

    # ── RUN COMMAND ───────────────────────────────────────────────────────────
    def _run(self):
        cmd = self.cmd.get().strip()
        if not cmd or cmd.startswith("Ask the agent"): return
        self.cmd.delete(0, "end")
        self.cmd_history.append(cmd)
        self.cmd_hist_idx = -1
        self.run_btn.configure(state="disabled", bg=BG3)
        self.agent_status.configure(text="thinking…", fg=ACCENT)
        self.agent_dot.configure(fg=ACCENT)
        self.agent_log.configure(text="")

        def thread():
            try:
                calls = self._decide(cmd, self.history)
                self.history.append(f"User: {cmd}")

                def log(msg):
                    self.after(0, lambda m=msg: self.agent_log.configure(text=m[:80]))

                self.executor.run(calls, log)
                self.history.append(f"Done: {cmd}")
                self.after(0, lambda: self.push_notification("Agent", f"Done: {cmd[:40]}", "success"))
            except Exception as e:
                self.after(0, lambda: (
                    self.agent_log.configure(text=f"Error: {e}", fg=ERROR),
                    self.push_notification("Error", str(e)[:50], "error")
                ))
            finally:
                self.after(0, lambda: (
                    self.run_btn.configure(state="normal", bg=ACCENT2),
                    self.agent_status.configure(text="ready", fg=TEXT3),
                    self.agent_dot.configure(fg=SUCCESS)
                ))

        threading.Thread(target=thread, daemon=True).start()

    # ── CLOCK & STATS ─────────────────────────────────────────────────────────
    def _tick(self):
        now = datetime.now()
        self.clock_lbl.configure(text=now.strftime("%I:%M %p"))
        self.date_lbl.configure(text=now.strftime("%a, %b %d"))
        self.after(1000, self._tick)

    def _poll_stats(self):
        try:
            cpu = psutil.cpu_percent(interval=None)
            ram = psutil.virtual_memory().percent
            cpu_color = ERROR if cpu > 80 else WARNING if cpu > 50 else ACCENT
            ram_color = ERROR if ram > 85 else WARNING if ram > 65 else SUCCESS
            self.cpu_lbl.configure(text=f"{cpu:.0f}%", fg=cpu_color)
            self.ram_lbl.configure(text=f"{ram:.0f}%", fg=ram_color)
        except:
            pass
        self.after(2000, self._poll_stats)


if __name__ == "__main__":
    MiniOS().mainloop()
