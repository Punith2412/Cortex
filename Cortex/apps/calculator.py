import tkinter as tk
import math
from config import *

class Calculator(tk.Frame):
    def __init__(self, parent):
        super().__init__(parent, bg=BG)
        self.expr    = ""
        self.history = []
        self._build()

    def _build(self):
        # outer layout: keypad left, history right
        outer = tk.Frame(self, bg=BG)
        outer.pack(fill="both", expand=True, padx=20, pady=16)

        # ── Left: display + buttons ───────────────────────────────────────────
        left = tk.Frame(outer, bg=BG)
        left.pack(side="left", fill="both", expand=True)

        # Display
        disp = tk.Frame(left, bg=BG3)
        disp.pack(fill="x", pady=(0, 12))
        tk.Frame(disp, bg=BORDER, height=1).pack(fill="x")

        self.expr_lbl = tk.Label(disp, text="", bg=BG3, fg=TEXT3,
                                  font=("Cascadia Code", 13), anchor="e")
        self.expr_lbl.pack(fill="x", padx=16, pady=(12, 0))

        self.result_lbl = tk.Label(disp, text="0", bg=BG3, fg=TEXT,
                                    font=("Cascadia Code", 32, "bold"), anchor="e")
        self.result_lbl.pack(fill="x", padx=16)

        self.mem_lbl = tk.Label(disp, text="M: —", bg=BG3, fg=TEXT3,
                                 font=("Cascadia Code", 9), anchor="w")
        self.mem_lbl.pack(fill="x", padx=16, pady=(0, 8))
        tk.Frame(disp, bg=BORDER, height=1).pack(fill="x")

        # Button grid
        rows = [
            [("MC",  "mem_clear",  BG3),   ("MR",  "mem_recall", BG3), ("M+",  "mem_add",   BG3), ("M−", "mem_sub",  BG3)],
            [("sin", "SIN",  BG3), ("cos", "COS", BG3), ("tan", "TAN", BG3), ("√",   "SQRT", BG3)],
            [("C",   "C",    "#1a2030"), ("±",   "±",   BG3),  ("%",  "%",   BG3),  ("÷",  "÷",  BG3)],
            [("7",   "7",    BG3), ("8",   "8",   BG3), ("9",  "9",   BG3),  ("×",  "×",  "#1a2a40")],
            [("4",   "4",    BG3), ("5",   "5",   BG3), ("6",  "6",   BG3),  ("−",  "−",  "#1a2a40")],
            [("1",   "1",    BG3), ("2",   "2",   BG3), ("3",  "3",   BG3),  ("+",  "+",  "#1a2a40")],
            [("0",   "0",    BG3), (".",   ".",   BG3), ("⌫",  "⌫",   BG3),  ("=",  "=",  ACCENT2)],
        ]

        btn_frame = tk.Frame(left, bg=BG)
        btn_frame.pack(fill="both", expand=True)
        self.memory = None

        for r, row in enumerate(rows):
            btn_frame.rowconfigure(r, weight=1)
            for c, (label, action, color) in enumerate(row):
                btn_frame.columnconfigure(c, weight=1)
                fg = "white" if action in ("=",) else (WARNING if action in ("C",) else TEXT)
                if action == "=":
                    fg = "white"
                btn = tk.Button(btn_frame, text=label, bg=color, fg=fg,
                                relief="flat", font=("Cascadia Code", 13),
                                activebackground=BORDER2, activeforeground=TEXT,
                                cursor="hand2",
                                command=lambda a=action: self._press(a))
                btn.grid(row=r, column=c, padx=2, pady=2, sticky="nsew")

        # ── Right: history panel ──────────────────────────────────────────────
        tk.Frame(outer, bg=BORDER, width=1).pack(side="left", fill="y", padx=12)
        right = tk.Frame(outer, bg=BG2, width=200)
        right.pack(side="left", fill="y")
        right.pack_propagate(False)

        tk.Label(right, text="History", bg=BG2, fg=TEXT3,
                 font=(FONT_MAIN, 10, "bold"), anchor="w",
                 padx=12).pack(fill="x", pady=(10, 0))
        tk.Frame(right, bg=BORDER, height=1).pack(fill="x", pady=4)

        self.hist_frame = tk.Frame(right, bg=BG2)
        self.hist_frame.pack(fill="both", expand=True, padx=8)

    def _press(self, key):
        if key == "C":
            self.expr = ""
            self.result_lbl.configure(text="0")
            self.expr_lbl.configure(text="")
        elif key == "=":
            self._evaluate()
        elif key == "⌫":
            self.expr = self.expr[:-1]
            self.result_lbl.configure(text=self.expr or "0")
        elif key == "±":
            if self.expr.startswith("-"): self.expr = self.expr[1:]
            else: self.expr = "-" + self.expr
            self.result_lbl.configure(text=self.expr)
        elif key == "SQRT":
            try:
                result = str(math.sqrt(float(self.expr)))
                self._add_history(f"√({self.expr})", result)
                self.result_lbl.configure(text=result)
                self.expr = result
            except: pass
        elif key in ("SIN", "COS", "TAN"):
            try:
                val    = float(self.expr)
                result = str(round(getattr(math, key.lower())(math.radians(val)), 8))
                self._add_history(f"{key.lower()}({self.expr}°)", result)
                self.result_lbl.configure(text=result)
                self.expr = result
            except: pass
        elif key == "mem_clear":
            self.memory = None
            self.mem_lbl.configure(text="M: —")
        elif key == "mem_recall":
            if self.memory is not None:
                self.expr = str(self.memory)
                self.result_lbl.configure(text=self.expr)
        elif key == "mem_add":
            try: self.memory = (self.memory or 0) + float(self.expr); self.mem_lbl.configure(text=f"M: {self.memory}")
            except: pass
        elif key == "mem_sub":
            try: self.memory = (self.memory or 0) - float(self.expr); self.mem_lbl.configure(text=f"M: {self.memory}")
            except: pass
        else:
            self.expr += key
            self.result_lbl.configure(text=self.expr)
            self.expr_lbl.configure(text="")

    def _evaluate(self):
        try:
            raw    = self.expr.replace("×","*").replace("÷","/").replace("−","-")
            result = str(eval(raw))
            self._add_history(self.expr, result)
            self.result_lbl.configure(text=result)
            self.expr_lbl.configure(text=self.expr + " =")
            self.expr = result
        except:
            self.result_lbl.configure(text="Error")
            self.expr = ""

    def _add_history(self, expr, result):
        self.history.append((expr, result))
        # build history entry widget
        row = tk.Frame(self.hist_frame, bg=BG3)
        row.pack(fill="x", pady=1)
        tk.Label(row, text=expr, bg=BG3, fg=TEXT3,
                 font=("Cascadia Code", 9), anchor="e").pack(fill="x", padx=6, pady=(4,0))
        tk.Label(row, text=result, bg=BG3, fg=ACCENT,
                 font=("Cascadia Code", 11, "bold"), anchor="e").pack(fill="x", padx=6, pady=(0,4))

    def show_result(self, expr: str, result: str):
        self.expr_lbl.configure(text=expr + " =")
        self.result_lbl.configure(text=result)
        self.expr = result
        self._add_history(expr, result)
