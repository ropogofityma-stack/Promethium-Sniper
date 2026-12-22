#!/usr/bin/env python3
"""Promethium Sniper - local Discord username candidate manager.

This app generates candidates locally. It does not automate or bulk-query
Discord's undocumented availability endpoint. Users verify candidates through
Discord's own interface and record the result here.
"""

from __future__ import annotations

import csv
import itertools
import json
import math
import os
import random
import string
import sys
import traceback
import webbrowser
from datetime import datetime
from pathlib import Path
import tkinter as tk
from tkinter import ttk, messagebox, filedialog

APP_NAME = "Promethium Sniper"
APP_VERSION = "2.0"
DISCORD_URL = "https://discord.com/channels/@me"
DEFAULT_SETTINGS = {
    "min_length": 4,
    "max_length": 5,
    "batch_size": 1000,
    "use_letters": True,
    "use_digits": True,
    "use_underscore": True,
    "use_dot": True,
    "avoid_bad_dots": True,
    "random_order": True,
}

BG = "#0b0b12"
PANEL = "#13131f"
PANEL_2 = "#1a1929"
BORDER = "#302646"
PURPLE = "#9b5cff"
PURPLE_HI = "#b486ff"
TEXT = "#f2edff"
MUTED = "#aaa2bd"
GREEN = "#62d99a"
RED = "#ff7185"
YELLOW = "#f4c96b"


def data_directory() -> Path:
    """Store data beside the executable, or beside the script in source mode."""
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parent


DATA_DIR = data_directory()
DATA_FILE = DATA_DIR / "promethium_sniper_data.json"
ERROR_LOG = DATA_DIR / "promethium_sniper_error.log"


def log_exception(exc_type, exc_value, exc_tb) -> None:
    try:
        with ERROR_LOG.open("a", encoding="utf-8") as fp:
            fp.write("\n" + "=" * 72 + "\n")
            fp.write(datetime.now().isoformat(timespec="seconds") + "\n")
            traceback.print_exception(exc_type, exc_value, exc_tb, file=fp)
    except Exception:
        pass


def valid_candidate(name: str, settings: dict) -> bool:
    if not (2 <= len(name) <= 32):
        return False
    if settings.get("avoid_bad_dots", True):
        if name.startswith(".") or name.endswith(".") or ".." in name:
            return False
    return True


def make_charset(settings: dict) -> str:
    chars = ""
    if settings.get("use_letters", True):
        chars += string.ascii_lowercase
    if settings.get("use_digits", True):
        chars += string.digits
    if settings.get("use_underscore", True):
        chars += "_"
    if settings.get("use_dot", True):
        chars += "."
    return "".join(dict.fromkeys(chars))


def theoretical_count(min_len: int, max_len: int, charset: str, avoid_bad_dots: bool) -> int:
    """Estimate the generated space, subtracting invalid dot placements."""
    base = len(charset)
    if not base:
        return 0
    has_dot = "." in charset
    total = 0
    for n in range(min_len, max_len + 1):
        count = base ** n
        if avoid_bad_dots and has_dot:
            # Count strings containing no leading/trailing or adjacent dots.
            # Dynamic programming over (position, previous_was_dot).
            non_dot = base - 1
            dp_not_dot, dp_dot = 0, 0
            for pos in range(n):
                if pos == 0:
                    dp_not_dot, dp_dot = non_dot, 0
                else:
                    dp_not_dot, dp_dot = (dp_not_dot + dp_dot) * non_dot, dp_not_dot
            # The recurrence counts valid prefixes; final dot is disallowed.
            count = dp_not_dot
        total += count
    return total


class PromethiumApp:
    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title(f"{APP_NAME} | v{APP_VERSION}")
        self.root.geometry("1060x720")
        self.root.minsize(720, 560)
        self.root.configure(bg=BG)
        self.root.report_callback_exception = self._tk_exception

        self.settings = DEFAULT_SETTINGS.copy()
        self.records: list[dict] = []
        self._resize_job = None
        self._load_data()
        self._build_style()
        self._build_ui()
        self._refresh_table()
        self._update_counts()
        self.root.bind("<Configure>", self._on_resize)
        self.root.protocol("WM_DELETE_WINDOW", self._on_close)

    def _tk_exception(self, exc, val, tb):
        log_exception(exc, val, tb)
        messagebox.showerror(
            APP_NAME,
            f"Something went wrong. Details were saved to:\n{ERROR_LOG}\n\n{val}",
            parent=self.root,
        )

    def _build_style(self):
        style = ttk.Style(self.root)
        try:
            style.theme_use("clam")
        except tk.TclError:
            pass
        style.configure("TFrame", background=BG)
        style.configure("Panel.TFrame", background=PANEL)
        style.configure("Panel2.TFrame", background=PANEL_2)
        style.configure("TLabel", background=BG, foreground=TEXT, font=("Segoe UI", 10))
        style.configure("Muted.TLabel", background=BG, foreground=MUTED, font=("Segoe UI", 9))
        style.configure("Panel.TLabel", background=PANEL, foreground=TEXT, font=("Segoe UI", 10))
        style.configure("PanelMuted.TLabel", background=PANEL, foreground=MUTED, font=("Segoe UI", 9))
        style.configure("Title.TLabel", background=BG, foreground=TEXT, font=("Segoe UI", 25, "bold"))
        style.configure("Subtitle.TLabel", background=BG, foreground=PURPLE_HI, font=("Segoe UI", 9, "bold"))
        style.configure("TNotebook", background=BG, borderwidth=0, tabmargins=(0, 4, 0, 0))
        style.configure("TNotebook.Tab", background=PANEL_2, foreground=MUTED,
                        padding=(18, 10), font=("Segoe UI", 10, "bold"), borderwidth=0)
        style.map("TNotebook.Tab", background=[("selected", PURPLE)],
                  foreground=[("selected", "#ffffff")])
        style.configure("Treeview", background="#10101a", fieldbackground="#10101a",
                        foreground=TEXT, rowheight=29, borderwidth=0,
                        font=("Segoe UI", 9))
        style.configure("Treeview.Heading", background=PANEL_2, foreground=PURPLE_HI,
                        relief="flat", font=("Segoe UI", 9, "bold"), padding=(8, 8))
        style.map("Treeview", background=[("selected", "#40246b")],
                  foreground=[("selected", "#ffffff")])
        style.configure("Vertical.TScrollbar", background=PANEL_2, troughcolor=BG,
                        arrowcolor=MUTED, bordercolor=BG)
        style.configure("Horizontal.TScrollbar", background=PANEL_2, troughcolor=BG,
                        arrowcolor=MUTED, bordercolor=BG)
        style.configure("TEntry", fieldbackground="#10101a", foreground=TEXT,
                        insertcolor=TEXT, bordercolor=BORDER, padding=7)
        style.configure("TSpinbox", fieldbackground="#10101a", foreground=TEXT,
                        arrowcolor=PURPLE_HI, bordercolor=BORDER, padding=6)
        style.configure("TCheckbutton", background=PANEL, foreground=TEXT,
                        font=("Segoe UI", 10))
        style.map("TCheckbutton", background=[("active", PANEL)],
                  foreground=[("active", PURPLE_HI)])
        style.configure("Primary.TButton", background=PURPLE, foreground="#ffffff",
                        padding=(14, 9), borderwidth=0, font=("Segoe UI", 9, "bold"))
        style.map("Primary.TButton", background=[("active", PURPLE_HI), ("disabled", "#514267")])
        style.configure("Secondary.TButton", background=PANEL_2, foreground=TEXT,
                        padding=(12, 8), borderwidth=0, font=("Segoe UI", 9, "bold"))
        style.map("Secondary.TButton", background=[("active", "#302442")])
        style.configure("Danger.TButton", background="#512331", foreground="#ffdce2",
                        padding=(12, 8), borderwidth=0, font=("Segoe UI", 9, "bold"))
        style.map("Danger.TButton", background=[("active", "#713044")])

    def _build_ui(self):
        self.root.columnconfigure(0, weight=1)
        self.root.rowconfigure(1, weight=1)

        header = tk.Frame(self.root, bg=BG, padx=22, pady=14)
        header.grid(row=0, column=0, sticky="ew")
        header.columnconfigure(0, weight=1)
        self.title_label = tk.Label(header, text="PROMETHIUM SNIPER", bg=BG, fg=TEXT,
                                    font=("Segoe UI", 25, "bold"), anchor="w")
        self.title_label.grid(row=0, column=0, sticky="ew")
        tk.Label(header, text="DISCORD USERNAME CANDIDATE STUDIO  •  LOCAL GENERATION",
                 bg=BG, fg=PURPLE_HI, font=("Segoe UI", 9, "bold"), anchor="w").grid(
                     row=1, column=0, sticky="ew", pady=(2, 0))
        tk.Label(header, text=f"v{APP_VERSION}", bg=BG, fg=MUTED,
                 font=("Segoe UI", 9)).grid(row=0, column=1, rowspan=2, padx=(12, 0), sticky="e")
        tk.Frame(self.root, bg=BORDER, height=1).grid(row=0, column=0, sticky="sew")

        body = ttk.Frame(self.root, padding=(18, 14, 18, 10))
        body.grid(row=1, column=0, sticky="nsew")
        body.columnconfigure(0, weight=1)
        body.rowconfigure(0, weight=1)
        self.tabs = ttk.Notebook(body)
        self.tabs.grid(row=0, column=0, sticky="nsew")

        self.scan_tab = ttk.Frame(self.tabs, padding=14)
        self.features_tab = ttk.Frame(self.tabs, padding=18)
        self.saved_tab = ttk.Frame(self.tabs, padding=14)
        self.tabs.add(self.scan_tab, text="  CANDIDATES  ")
        self.tabs.add(self.features_tab, text="  FEATURES  ")
        self.tabs.add(self.saved_tab, text="  SAVED LIST  ")

        self._build_scan_tab()
        self._build_features_tab()
        self._build_saved_tab()

        self.status_var = tk.StringVar(value="Ready • Candidate generation runs locally on this PC")
        status = tk.Frame(self.root, bg=PANEL, padx=18, pady=8)
        status.grid(row=2, column=0, sticky="ew")
        status.columnconfigure(0, weight=1)
        tk.Label(status, textvariable=self.status_var, bg=PANEL, fg=MUTED,
                 font=("Segoe UI", 9), anchor="w").grid(row=0, column=0, sticky="ew")
        tk.Label(status, text="PROMETHIUM", bg=PANEL, fg=PURPLE_HI,
                 font=("Segoe UI", 8, "bold")).grid(row=0, column=1, sticky="e")

    def _build_scan_tab(self):
        tab = self.scan_tab
        tab.columnconfigure(0, weight=1)
        tab.rowconfigure(2, weight=1)

        top = tk.Frame(tab, bg=PANEL, padx=15, pady=13,
                       highlightbackground=BORDER, highlightthickness=1)
        top.grid(row=0, column=0, sticky="ew", pady=(0, 12))
        top.columnconfigure(0, weight=1)
        tk.Label(top, text="Candidate generator", bg=PANEL, fg=TEXT,
                 font=("Segoe UI", 13, "bold")).grid(row=0, column=0, sticky="w")
        self.range_summary = tk.Label(top, text="", bg=PANEL, fg=PURPLE_HI,
                                      font=("Segoe UI", 9, "bold"))
        self.range_summary.grid(row=0, column=1, sticky="e")
        tk.Label(top, text=("Create username ideas locally, then verify them yourself in Discord. "
                            "No bulk requests or account login."),
                 bg=PANEL, fg=MUTED, font=("Segoe UI", 9), anchor="w").grid(
                     row=1, column=0, columnspan=2, sticky="ew", pady=(5, 11))
        controls = tk.Frame(top, bg=PANEL)
        controls.grid(row=2, column=0, columnspan=2, sticky="ew")
        self.batch_var = tk.StringVar(value=str(self.settings["batch_size"]))
        tk.Label(controls, text="Generate", bg=PANEL, fg=MUTED,
                 font=("Segoe UI", 9)).pack(side="left", padx=(0, 7))
        self.batch_spin = ttk.Spinbox(controls, from_=1, to=100000, width=9,
                                      textvariable=self.batch_var)
        self.batch_spin.pack(side="left", padx=(0, 12))
        ttk.Button(controls, text="GENERATE CANDIDATES", style="Primary.TButton",
                   command=self.generate_candidates).pack(side="left", padx=(0, 8))
        ttk.Button(controls, text="OPEN DISCORD", style="Secondary.TButton",
                   command=self.open_discord).pack(side="left")

        tools = tk.Frame(tab, bg=BG)
        tools.grid(row=1, column=0, sticky="ew", pady=(0, 8))
        tools.columnconfigure(1, weight=1)
        tk.Label(tools, text="Search", bg=BG, fg=MUTED,
                 font=("Segoe UI", 9)).grid(row=0, column=0, padx=(0, 8), sticky="w")
        self.search_var = tk.StringVar()
        self.search_var.trace_add("write", lambda *_: self._refresh_table())
        search = ttk.Entry(tools, textvariable=self.search_var)
        search.grid(row=0, column=1, sticky="ew", padx=(0, 10))
        ttk.Button(tools, text="COPY SELECTED", style="Secondary.TButton",
                   command=self.copy_selected).grid(row=0, column=2, padx=(0, 6))
        ttk.Button(tools, text="COPY + OPEN DISCORD", style="Secondary.TButton",
                   command=self.copy_and_open).grid(row=0, column=3)

        table_wrap = tk.Frame(tab, bg=PANEL, highlightbackground=BORDER, highlightthickness=1)
        table_wrap.grid(row=2, column=0, sticky="nsew")
        table_wrap.columnconfigure(0, weight=1)
        table_wrap.rowconfigure(0, weight=1)
        self.tree = ttk.Treeview(table_wrap, columns=("username", "length", "status", "created"),
                                 show="headings", selectmode="extended")
        self.tree.heading("username", text="USERNAME")
        self.tree.heading("length", text="LENGTH")
        self.tree.heading("status", text="VERIFICATION")
        self.tree.heading("created", text="ADDED")
        self.tree.column("username", width=260, minwidth=120, anchor="w")
        self.tree.column("length", width=90, minwidth=65, anchor="center")
        self.tree.column("status", width=160, minwidth=110, anchor="center")
        self.tree.column("created", width=150, minwidth=100, anchor="center")
        ybar = ttk.Scrollbar(table_wrap, orient="vertical", command=self.tree.yview)
        xbar = ttk.Scrollbar(table_wrap, orient="horizontal", command=self.tree.xview)
        self.tree.configure(yscrollcommand=ybar.set, xscrollcommand=xbar.set)
        self.tree.grid(row=0, column=0, sticky="nsew")
        ybar.grid(row=0, column=1, sticky="ns")
        xbar.grid(row=1, column=0, sticky="ew")
        self.tree.tag_configure("Available", foreground=GREEN)
        self.tree.tag_configure("Taken", foreground=RED)
        self.tree.tag_configure("Unverified", foreground=TEXT)
        self.tree.bind("<Double-1>", lambda _e: self.copy_selected())

        bottom = tk.Frame(tab, bg=BG)
        bottom.grid(row=3, column=0, sticky="ew", pady=(10, 0))
        bottom.columnconfigure(0, weight=1)
        self.count_var = tk.StringVar(value="0 candidates • 0 available • 0 taken • 0 unverified")
        tk.Label(bottom, textvariable=self.count_var, bg=BG, fg=MUTED,
                 font=("Segoe UI", 9), anchor="w").grid(row=0, column=0, sticky="w")
        ttk.Button(bottom, text="MARK AVAILABLE", style="Secondary.TButton",
                   command=lambda: self.mark_selected("Available")).grid(row=0, column=1, padx=(5, 0))
        ttk.Button(bottom, text="MARK TAKEN", style="Secondary.TButton",
                   command=lambda: self.mark_selected("Taken")).grid(row=0, column=2, padx=(5, 0))
        ttk.Button(bottom, text="RESET STATUS", style="Secondary.TButton",
                   command=lambda: self.mark_selected("Unverified")).grid(row=0, column=3, padx=(5, 0))

    def _build_features_tab(self):
        tab = self.features_tab
        tab.columnconfigure(0, weight=1)
        tk.Label(tab, text="FEATURES & GENERATION SETTINGS", bg=BG, fg=TEXT,
                 font=("Segoe UI", 15, "bold")).grid(row=0, column=0, sticky="w")
        tk.Label(tab, text="Choose the username length range and characters to generate.",
                 bg=BG, fg=MUTED, font=("Segoe UI", 9)).grid(row=1, column=0, sticky="w", pady=(5, 16))

        length_card = tk.Frame(tab, bg=PANEL, padx=18, pady=16,
                               highlightbackground=BORDER, highlightthickness=1)
        length_card.grid(row=2, column=0, sticky="ew", pady=(0, 12))
        length_card.columnconfigure(1, weight=1)
        tk.Label(length_card, text="USERNAME LENGTH", bg=PANEL, fg=PURPLE_HI,
                 font=("Segoe UI", 10, "bold")).grid(row=0, column=0, columnspan=4, sticky="w", pady=(0, 12))
        tk.Label(length_card, text="From", bg=PANEL, fg=MUTED).grid(row=1, column=0, sticky="w")
        self.min_var = tk.StringVar(value=str(self.settings["min_length"]))
        self.max_var = tk.StringVar(value=str(self.settings["max_length"]))
        ttk.Spinbox(length_card, from_=2, to=32, width=8, textvariable=self.min_var).grid(
            row=1, column=1, sticky="w", padx=(8, 25))
        tk.Label(length_card, text="To", bg=PANEL, fg=MUTED).grid(row=1, column=2, sticky="w")
        ttk.Spinbox(length_card, from_=2, to=32, width=8, textvariable=self.max_var).grid(
            row=1, column=3, sticky="w", padx=(8, 0))
        tk.Label(length_card, text="Example: From 5 to 8 generates lengths 5, 6, 7 and 8.",
                 bg=PANEL, fg=MUTED, font=("Segoe UI", 9)).grid(
                     row=2, column=0, columnspan=4, sticky="w", pady=(10, 0))

        charset_card = tk.Frame(tab, bg=PANEL, padx=18, pady=16,
                                highlightbackground=BORDER, highlightthickness=1)
        charset_card.grid(row=3, column=0, sticky="ew", pady=(0, 12))
        tk.Label(charset_card, text="CHARACTER SET", bg=PANEL, fg=PURPLE_HI,
                 font=("Segoe UI", 10, "bold")).grid(row=0, column=0, columnspan=4, sticky="w", pady=(0, 10))
        self.letters_var = tk.BooleanVar(value=self.settings["use_letters"])
        self.digits_var = tk.BooleanVar(value=self.settings["use_digits"])
        self.underscore_var = tk.BooleanVar(value=self.settings["use_underscore"])
        self.dot_var = tk.BooleanVar(value=self.settings["use_dot"])
        for col, (label, var) in enumerate((("Letters a-z", self.letters_var),
                                             ("Digits 0-9", self.digits_var),
                                             ("Underscore _", self.underscore_var),
                                             ("Period .", self.dot_var))):
            ttk.Checkbutton(charset_card, text=label, variable=var).grid(
                row=1, column=col, sticky="w", padx=(0, 14))
        self.dots_var = tk.BooleanVar(value=self.settings["avoid_bad_dots"])
        ttk.Checkbutton(charset_card, text="Avoid leading, trailing, or consecutive periods",
                        variable=self.dots_var).grid(row=2, column=0, columnspan=4,
                                                     sticky="w", pady=(12, 0))

        amount_card = tk.Frame(tab, bg=PANEL, padx=18, pady=16,
                               highlightbackground=BORDER, highlightthickness=1)
        amount_card.grid(row=4, column=0, sticky="ew", pady=(0, 14))
        tk.Label(amount_card, text="GENERATION", bg=PANEL, fg=PURPLE_HI,
                 font=("Segoe UI", 10, "bold")).grid(row=0, column=0, sticky="w")
        tk.Label(amount_card, text="Candidates per batch", bg=PANEL, fg=MUTED).grid(
            row=1, column=0, sticky="w", pady=(10, 0))
        self.batch_settings_var = tk.StringVar(value=str(self.settings["batch_size"]))
        ttk.Spinbox(amount_card, from_=1, to=100000, width=12,
                    textvariable=self.batch_settings_var).grid(row=1, column=1, sticky="w", padx=12, pady=(10, 0))
        self.random_var = tk.BooleanVar(value=self.settings["random_order"])
        ttk.Checkbutton(amount_card, text="Randomized candidates (recommended)",
                        variable=self.random_var).grid(row=2, column=0, columnspan=2,
                                                       sticky="w", pady=(10, 0))

        buttons = tk.Frame(tab, bg=BG)
        buttons.grid(row=5, column=0, sticky="w")
        ttk.Button(buttons, text="SAVE SETTINGS", style="Primary.TButton",
                   command=self.save_settings).pack(side="left", padx=(0, 8))
        ttk.Button(buttons, text="RESET DEFAULTS", style="Secondary.TButton",
                   command=self.reset_settings).pack(side="left")

        note = tk.Label(tab,
            text=("Note: generation is local and instant. Promethium Sniper does not bulk-query Discord. "
                  "Use Copy + Open Discord to verify candidates in Discord's official interface, "
                  "then mark them Available or Taken here."),
            bg=BG, fg=YELLOW, font=("Segoe UI", 9), justify="left", wraplength=850)
        note.grid(row=6, column=0, sticky="ew", pady=(18, 0))

    def _build_saved_tab(self):
        tab = self.saved_tab
        tab.columnconfigure(0, weight=1)
        tk.Label(tab, text="SAVED CANDIDATES", bg=BG, fg=TEXT,
                 font=("Segoe UI", 15, "bold")).grid(row=0, column=0, sticky="w")
        tk.Label(tab, text="Your generated names and verification labels are saved automatically on this PC.",
                 bg=BG, fg=MUTED, font=("Segoe UI", 9)).grid(row=1, column=0, sticky="w", pady=(5, 16))
        card = tk.Frame(tab, bg=PANEL, padx=18, pady=17,
                        highlightbackground=BORDER, highlightthickness=1)
        card.grid(row=2, column=0, sticky="ew", pady=(0, 12))
        card.columnconfigure(0, weight=1)
        self.storage_var = tk.StringVar(value=str(DATA_FILE))
        tk.Label(card, text="DATA FILE", bg=PANEL, fg=PURPLE_HI,
                 font=("Segoe UI", 9, "bold")).grid(row=0, column=0, sticky="w")
        tk.Label(card, textvariable=self.storage_var, bg=PANEL, fg=TEXT,
                 font=("Consolas", 9), wraplength=820, justify="left").grid(
                     row=1, column=0, sticky="w", pady=(5, 0))
        actions = tk.Frame(tab, bg=BG)
        actions.grid(row=3, column=0, sticky="w")
        ttk.Button(actions, text="EXPORT CSV", style="Primary.TButton",
                   command=self.export_csv).pack(side="left", padx=(0, 8))
        ttk.Button(actions, text="EXPORT TXT", style="Secondary.TButton",
                   command=self.export_txt).pack(side="left", padx=(0, 8))
        ttk.Button(actions, text="CLEAR SAVED LIST", style="Danger.TButton",
                   command=self.clear_records).pack(side="left")
        tk.Label(tab,
                 text="Tip: export a CSV to open your list in Excel or another spreadsheet app.",
                 bg=BG, fg=MUTED, font=("Segoe UI", 9)).grid(row=4, column=0, sticky="w", pady=(18, 0))

    def _on_resize(self, event):
        if event.widget is not self.root:
            return
        if self._resize_job:
            try:
                self.root.after_cancel(self._resize_job)
            except tk.TclError:
                pass
        self._resize_job = self.root.after(70, self._fit_title)

    def _fit_title(self):
        self._resize_job = None
        width = max(350, self.root.winfo_width() - 70)
        size = max(14, min(27, int(width / 34)))
        self.title_label.configure(font=("Segoe UI", size, "bold"))
        try:
            self.range_summary.configure(text=f"RANGE  {self.settings['min_length']}–{self.settings['max_length']} CHARACTERS")
        except AttributeError:
            pass

    def _load_data(self):
        if not DATA_FILE.exists():
            return
        try:
            data = json.loads(DATA_FILE.read_text(encoding="utf-8"))
            loaded_settings = data.get("settings", {})
            for key, default in DEFAULT_SETTINGS.items():
                if key in loaded_settings:
                    self.settings[key] = loaded_settings[key]
            records = data.get("records", [])
            if isinstance(records, list):
                seen = set()
                for item in records:
                    if not isinstance(item, dict):
                        continue
                    name = str(item.get("username", ""))
                    status = item.get("status", "Unverified")
                    if name and name not in seen and status in ("Available", "Taken", "Unverified"):
                        seen.add(name)
                        self.records.append({
                            "username": name,
                            "status": status,
                            "created": str(item.get("created", "")),
                        })
        except Exception as exc:
            log_exception(type(exc), exc, exc.__traceback__)

    def _save_data(self):
        try:
            payload = {"settings": self.settings, "records": self.records}
            temp = DATA_FILE.with_suffix(".tmp")
            temp.write_text(json.dumps(payload, indent=2), encoding="utf-8")
            temp.replace(DATA_FILE)
        except Exception as exc:
            log_exception(type(exc), exc, exc.__traceback__)
            self.status_var.set(f"Could not save data: {exc}")

    def _get_settings_from_ui(self, show_errors=True):
        try:
            min_len = int(self.min_var.get())
            max_len = int(self.max_var.get())
            batch_size = int(self.batch_settings_var.get())
            if not (2 <= min_len <= 32 and 2 <= max_len <= 32):
                raise ValueError("Username lengths must be between 2 and 32.")
            if min_len > max_len:
                raise ValueError("The 'From' length cannot be greater than the 'To' length.")
            if not (1 <= batch_size <= 100000):
                raise ValueError("Batch size must be between 1 and 100,000.")
            if not any((self.letters_var.get(), self.digits_var.get(),
                        self.underscore_var.get(), self.dot_var.get())):
                raise ValueError("Select at least one character group.")
            return {
                "min_length": min_len,
                "max_length": max_len,
                "batch_size": batch_size,
                "use_letters": self.letters_var.get(),
                "use_digits": self.digits_var.get(),
                "use_underscore": self.underscore_var.get(),
                "use_dot": self.dot_var.get(),
                "avoid_bad_dots": self.dots_var.get(),
                "random_order": self.random_var.get(),
            }
        except Exception as exc:
            if show_errors:
                messagebox.showerror(APP_NAME, str(exc), parent=self.root)
            return None

    def save_settings(self):
        new_settings = self._get_settings_from_ui()
        if new_settings is None:
            return
        self.settings = new_settings
        self.batch_var.set(str(self.settings["batch_size"]))
        self._save_data()
        self.range_summary.configure(text=f"RANGE  {self.settings['min_length']}–{self.settings['max_length']} CHARACTERS")
        chars = make_charset(self.settings)
        self.status_var.set(f"Settings saved • {self.settings['min_length']}–{self.settings['max_length']} chars • {len(chars)} character types")
        self._fit_title()

    def reset_settings(self):
        if not messagebox.askyesno(APP_NAME, "Reset generation settings to defaults?", parent=self.root):
            return
        self.settings = DEFAULT_SETTINGS.copy()
        self._sync_settings_ui()
        self._save_data()
        self.status_var.set("Default settings restored")
        self._fit_title()

    def _sync_settings_ui(self):
        self.min_var.set(str(self.settings["min_length"]))
        self.max_var.set(str(self.settings["max_length"]))
        self.batch_settings_var.set(str(self.settings["batch_size"]))
        self.batch_var.set(str(self.settings["batch_size"]))
        self.letters_var.set(self.settings["use_letters"])
        self.digits_var.set(self.settings["use_digits"])
        self.underscore_var.set(self.settings["use_underscore"])
        self.dot_var.set(self.settings["use_dot"])
        self.dots_var.set(self.settings["avoid_bad_dots"])
        self.random_var.set(self.settings["random_order"])

    def generate_candidates(self):
        try:
            batch_size = int(self.batch_var.get())
            if not 1 <= batch_size <= 100000:
                raise ValueError
        except ValueError:
            messagebox.showerror(APP_NAME, "Enter a batch size between 1 and 100,000.", parent=self.root)
            return

        # Read any unsaved settings on the Features tab before generation.
        new_settings = self._get_settings_from_ui(show_errors=False)
        if new_settings is not None:
            self.settings = new_settings
        self.settings["batch_size"] = batch_size
        charset = make_charset(self.settings)
        if not charset:
            messagebox.showerror(APP_NAME, "Your character set is empty. Open Features and select characters.", parent=self.root)
            return

        existing = {r["username"] for r in self.records}
        min_len = self.settings["min_length"]
        max_len = self.settings["max_length"]
        space = theoretical_count(min_len, max_len, charset, self.settings["avoid_bad_dots"])
        remaining = max(0, space - sum(1 for n in existing if min_len <= len(n) <= max_len))
        target = min(batch_size, remaining)
        if target <= 0:
            self.status_var.set("No new candidates available in this configured range/character set")
            messagebox.showinfo(APP_NAME, "All candidates in this selected range may already be in your saved list.", parent=self.root)
            return

        generated = []
        seen = set(existing)
        # Random mode avoids lexicographic sequences like aaaa, aaab, aaac.
        if self.settings["random_order"]:
            attempts = 0
            max_attempts = max(10000, target * 35)
            while len(generated) < target and attempts < max_attempts:
                n = random.randint(min_len, max_len)
                candidate = "".join(random.choice(charset) for _ in range(n))
                attempts += 1
                if candidate in seen or not valid_candidate(candidate, self.settings):
                    continue
                seen.add(candidate)
                generated.append(candidate)
        else:
            # Sequential mode is useful for systematic local enumeration.
            for n in range(min_len, max_len + 1):
                for combo in itertools.product(charset, repeat=n):
                    candidate = "".join(combo)
                    if candidate not in seen and valid_candidate(candidate, self.settings):
                        seen.add(candidate)
                        generated.append(candidate)
                        if len(generated) >= target:
                            break
                if len(generated) >= target:
                    break

        now = datetime.now().strftime("%Y-%m-%d %H:%M")
        self.records.extend({"username": name, "status": "Unverified", "created": now} for name in generated)
        self._save_data()
        self._refresh_table()
        self._update_counts()
        self.status_var.set(f"Generated {len(generated):,} candidates locally • no Discord requests sent")
        if len(generated) < target:
            messagebox.showinfo(APP_NAME,
                f"Generated {len(generated):,} of {target:,} requested candidates.\n"
                "The random generator reached its duplicate/validity attempt limit. Generate another batch to continue.",
                parent=self.root)

    def _refresh_table(self):
        if not hasattr(self, "tree"):
            return
        for item in self.tree.get_children():
            self.tree.delete(item)
        query = self.search_var.get().strip().lower() if hasattr(self, "search_var") else ""
        for idx, record in enumerate(self.records):
            name = record["username"]
            if query and query not in name.lower():
                continue
            status = record.get("status", "Unverified")
            self.tree.insert("", "end", iid=str(idx), values=(name, len(name), status,
                              record.get("created", "")), tags=(status,))
        self._update_counts()

    def _update_counts(self):
        if not hasattr(self, "count_var"):
            return
        counts = {"Available": 0, "Taken": 0, "Unverified": 0}
        for record in self.records:
            status = record.get("status", "Unverified")
            counts[status] = counts.get(status, 0) + 1
        self.count_var.set(f"{len(self.records):,} candidates  •  {counts['Available']:,} available  •  {counts['Taken']:,} taken  •  {counts['Unverified']:,} unverified")

    def _selected_indices(self):
        if not hasattr(self, "tree"):
            return []
        return [int(iid) for iid in self.tree.selection() if iid.isdigit()]

    def copy_selected(self):
        indices = self._selected_indices()
        if not indices:
            messagebox.showinfo(APP_NAME, "Select one or more candidates first.", parent=self.root)
            return
        names = [self.records[i]["username"] for i in indices]
        text = "\n".join(names)
        self.root.clipboard_clear()
        self.root.clipboard_append(text)
        self.status_var.set(f"Copied {len(names)} candidate(s) to clipboard")

    def copy_and_open(self):
        indices = self._selected_indices()
        if len(indices) != 1:
            messagebox.showinfo(APP_NAME, "Select exactly one candidate, then use Copy + Open Discord.", parent=self.root)
            return
        name = self.records[indices[0]]["username"]
        self.root.clipboard_clear()
        self.root.clipboard_append(name)
        try:
            webbrowser.open(DISCORD_URL)
        except Exception as exc:
            self.status_var.set(f"Copied @{name}; could not open browser: {exc}")
            return
        self.status_var.set(f"Copied @{name} • Discord opened; paste it into the official username editor to verify")
        messagebox.showinfo(APP_NAME,
            f"Copied @{name} to your clipboard and opened Discord.\n\n"
            "Paste it into Discord's official username editor. After Discord tells you whether it is available, "
            "return here and mark it Available or Taken.", parent=self.root)

    def open_discord(self):
        webbrowser.open(DISCORD_URL)
        self.status_var.set("Opened Discord in your default browser")

    def mark_selected(self, status):
        indices = self._selected_indices()
        if not indices:
            messagebox.showinfo(APP_NAME, "Select one or more candidates first.", parent=self.root)
            return
        for idx in indices:
            self.records[idx]["status"] = status
        self._save_data()
        self._refresh_table()
        # Restore selection after refreshing.
        for idx in indices:
            if self.tree.exists(str(idx)):
                self.tree.selection_add(str(idx))
        self.status_var.set(f"Marked {len(indices)} candidate(s) as {status.lower()}")

    def export_csv(self):
        if not self.records:
            messagebox.showinfo(APP_NAME, "There are no candidates to export yet.", parent=self.root)
            return
        path = filedialog.asksaveasfilename(parent=self.root, title="Export candidates as CSV",
            defaultextension=".csv", filetypes=[("CSV files", "*.csv")],
            initialfile="promethium_sniper_candidates.csv")
        if not path:
            return
        try:
            with open(path, "w", newline="", encoding="utf-8-sig") as fp:
                writer = csv.DictWriter(fp, fieldnames=["username", "status", "created"])
                writer.writeheader()
                writer.writerows(self.records)
            self.status_var.set(f"Exported CSV: {path}")
        except Exception as exc:
            messagebox.showerror(APP_NAME, f"Could not export CSV:\n{exc}", parent=self.root)

    def export_txt(self):
        if not self.records:
            messagebox.showinfo(APP_NAME, "There are no candidates to export yet.", parent=self.root)
            return
        path = filedialog.asksaveasfilename(parent=self.root, title="Export candidates as TXT",
            defaultextension=".txt", filetypes=[("Text files", "*.txt")],
            initialfile="promethium_sniper_candidates.txt")
        if not path:
            return
        try:
            with open(path, "w", encoding="utf-8") as fp:
                for record in self.records:
                    fp.write(f"{record['username']}\t{record.get('status', 'Unverified')}\n")
            self.status_var.set(f"Exported TXT: {path}")
        except Exception as exc:
            messagebox.showerror(APP_NAME, f"Could not export TXT:\n{exc}", parent=self.root)

    def clear_records(self):
        if not self.records:
            return
        if not messagebox.askyesno(APP_NAME,
            f"Delete all {len(self.records):,} saved candidates from this PC? This cannot be undone.",
            parent=self.root):
            return
        self.records.clear()
        self._save_data()
        self._refresh_table()
        self.status_var.set("Saved candidate list cleared")

    def _on_close(self):
        self._save_data()
        self.root.destroy()


def main():
    root = tk.Tk()
    try:
        PromethiumApp(root)
        root.mainloop()
    except Exception:
        exc_type, exc_value, exc_tb = sys.exc_info()
        log_exception(exc_type, exc_value, exc_tb)
        try:
            messagebox.showerror(APP_NAME,
                f"Promethium Sniper could not start. Error details saved to:\n{ERROR_LOG}\n\n{exc_value}")
        except Exception:
            pass
        raise


if __name__ == "__main__":
    main()
