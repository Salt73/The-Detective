"""The Detective — Noir Desktop GUI for Fake-News & Credibility Investigation.

Double-click `Start_The_Detective.bat` (or `the_detective.pyw`) to open The Detective:
- Paste any news headline or full article (English or Arabic) and click INVESTIGATE.
- Works reliably Online (Gemini AI) AND 100% Offline (Local RoBERTa + Forensic Clues).
- Shows a clear Credibility Verdict, 0-100 score meter, highlighted red flags & trust
  signals, verification steps, and 1-click TXT/CSV case dossier export.
"""
from __future__ import annotations

from datetime import datetime
from pathlib import Path
import queue
import threading
import tkinter as tk
from tkinter import filedialog, messagebox, ttk
import webbrowser

from detective_engine import (
    CaseReport,
    TheDetectiveEngine,
    export_cases_csv,
    export_cases_txt,
    get_api_key,
    save_api_key,
)

# Warm Noir-Amber & Charcoal Palette
BG_CHARCOAL = "#121113"     # midnight alley charcoal
BG_DESK = "#1c1a1e"         # detective desk card
BG_PAPER = "#252229"        # input/dossier surface
BORDER_NOIR = "#38323e"
TEXT_IVORY = "#f4efe6"
TEXT_SMOKE = "#a89f94"
AMBER_GOLD = "#e9a825"      # noir streetlamp amber
AMBER_HOVER = "#cf9118"
CRIMSON = "#d64545"         # LIKELY FAKE
EMERALD = "#2a9d8f"         # LIKELY REAL
SLATE = "#435066"

ENGINE_LABELS = {
    "⚡ Auto (Online → Offline)": "auto",
    "🌐 Online (Gemini AI)": "online",
    "🔌 Offline (100% Local)": "offline",
}

SAMPLE_CASES = [
    (
        "SHOCKING MIRACLE CURE EXPOSED!!!",
        "BREAKING: Doctors HATE this 100% guaranteed secret they don't want you to know!! "
        "SHARE BEFORE IT'S DELETED! Mainstream media refuses to cover this miracle cure that fixes everything overnight!!!",
    ),
    (
        "Global renewable energy capacity rose 14% in 2026, study finds",
        'According to a 2026 study published in Nature by researchers at Oxford University, global renewable energy capacity '
        'rose by 14 percent year-over-year. "Grid-scale battery storage has become the decisive factor," said a ministry '
        "spokesperson in an official statement released Tuesday.",
    ),
]


class TheDetectiveApp:
    """Thread-safe Tkinter noir desktop GUI for The Detective."""

    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        self.root.title("🕵️ The Detective — Fake-News & Credibility Investigator")
        self.root.geometry("1100x740")
        self.root.minsize(920, 620)
        self.root.configure(bg=BG_CHARCOAL)

        self.engine = TheDetectiveEngine()
        self.ui_queue: "queue.Queue[tuple[str, object]]" = queue.Queue()
        self.busy = False
        self.case_history: list[CaseReport] = []
        self._sample_idx = 0

        self._build_styles()
        self._build_ui()
        self._refresh_key_badge()
        self.root.after(100, self._poll_queue)

    def _build_styles(self) -> None:
        style = ttk.Style(self.root)
        try:
            style.theme_use("clam")
        except Exception:
            pass
        style.configure(
            "Noir.TCombobox",
            fieldbackground=BG_PAPER,
            background=BG_DESK,
            foreground=TEXT_IVORY,
            arrowcolor=AMBER_GOLD,
            bordercolor=BORDER_NOIR,
        )
        style.configure(
            "Noir.Horizontal.TProgressbar",
            troughcolor=BG_PAPER,
            background=AMBER_GOLD,
            bordercolor=BG_DESK,
        )

    def _build_ui(self) -> None:
        # ---- Top Header ----
        header = tk.Frame(self.root, bg=BG_CHARCOAL, padx=18, pady=12)
        header.pack(fill=tk.X)

        title_box = tk.Frame(header, bg=BG_CHARCOAL)
        title_box.pack(side=tk.LEFT)

        tk.Label(
            title_box,
            text="🕵️ THE DETECTIVE",
            font=("Segoe UI", 22, "bold"),
            fg=AMBER_GOLD,
            bg=BG_CHARCOAL,
        ).pack(anchor="w")

        tk.Label(
            title_box,
            text="“Every headline leaves fingerprints. Let's inspect the evidence.”",
            font=("Segoe UI", 9, "italic"),
            fg=TEXT_SMOKE,
            bg=BG_CHARCOAL,
        ).pack(anchor="w")

        top_actions = tk.Frame(header, bg=BG_CHARCOAL)
        top_actions.pack(side=tk.RIGHT)

        self.key_badge = tk.Label(
            top_actions,
            text="🔌 Offline Ready",
            font=("Segoe UI", 9, "bold"),
            fg=TEXT_IVORY,
            bg=BG_PAPER,
            padx=10,
            pady=5,
        )
        self.key_badge.pack(side=tk.LEFT, padx=(0, 8))

        self._make_btn(top_actions, "🔑 API Key", SLATE, "#333f52", self._open_api_key_dialog, padx=10, pady=5).pack(
            side=tk.LEFT, padx=4
        )
        self.offline_btn = self._make_btn(
            top_actions, "📦 Download Offline Model", "#5e4632", "#473424", self._start_prepare_offline, padx=10, pady=5
        )
        self.offline_btn.pack(side=tk.LEFT, padx=(4, 0))

        # ---- Controls Strip ----
        bar = tk.Frame(self.root, bg=BG_DESK, padx=16, pady=10, highlightbackground=BORDER_NOIR, highlightthickness=1)
        bar.pack(fill=tk.X, padx=18, pady=(0, 10))

        tk.Label(bar, text="ENGINE:", font=("Segoe UI", 9, "bold"), fg=TEXT_SMOKE, bg=BG_DESK).pack(side=tk.LEFT, padx=(0, 6))
        self.engine_var = tk.StringVar(value="⚡ Auto (Online → Offline)")
        ttk.Combobox(
            bar,
            textvariable=self.engine_var,
            values=list(ENGINE_LABELS.keys()),
            width=25,
            state="readonly",
            style="Noir.TCombobox",
            font=("Segoe UI", 9),
        ).pack(side=tk.LEFT, padx=(0, 14))

        self._make_btn(bar, "📋 Paste", SLATE, "#333f52", self._paste_clipboard, padx=10, pady=5).pack(side=tk.LEFT, padx=4)
        self._make_btn(bar, "🧪 Load Sample Case", "#4b3f5e", "#392f47", self._load_sample, padx=10, pady=5).pack(side=tk.LEFT, padx=4)
        self._make_btn(bar, "🗑️ Clear", "#49424b", "#363138", self._clear_all, padx=10, pady=5).pack(side=tk.LEFT, padx=4)

        self.history_count_var = tk.StringVar(value="📁 Cases logged: 0")
        tk.Label(
            bar,
            textvariable=self.history_count_var,
            font=("Segoe UI", 9, "bold"),
            fg=TEXT_SMOKE,
            bg=BG_DESK,
        ).pack(side=tk.RIGHT)

        # ---- Main Split Body (Left: Evidence Input | Right: Case Dossier) ----
        body = tk.Frame(self.root, bg=BG_CHARCOAL)
        body.pack(fill=tk.BOTH, expand=True, padx=18, pady=(0, 8))

        # Left Panel: Input
        left = tk.Frame(body, bg=BG_DESK, padx=14, pady=12, highlightbackground=BORDER_NOIR, highlightthickness=1)
        left.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(0, 10))

        tk.Label(left, text="📰 Headline (Optional)", font=("Segoe UI", 10, "bold"), fg=AMBER_GOLD, bg=BG_DESK).pack(anchor="w")
        self.headline_entry = tk.Entry(
            left,
            font=("Segoe UI", 10),
            bg=BG_PAPER,
            fg=TEXT_IVORY,
            insertbackground=AMBER_GOLD,
            relief=tk.FLAT,
        )
        self.headline_entry.pack(fill=tk.X, pady=(4, 10), ipady=6)

        tk.Label(left, text="📄 News Article or Claim Text", font=("Segoe UI", 10, "bold"), fg=AMBER_GOLD, bg=BG_DESK).pack(anchor="w")
        in_wrap = tk.Frame(left, bg=BG_PAPER)
        in_wrap.pack(fill=tk.BOTH, expand=True, pady=(4, 10))

        in_scroll = ttk.Scrollbar(in_wrap)
        in_scroll.pack(side=tk.RIGHT, fill=tk.Y)

        self.article_text = tk.Text(
            in_wrap,
            wrap=tk.WORD,
            font=("Segoe UI", 10),
            bg=BG_PAPER,
            fg=TEXT_IVORY,
            insertbackground=AMBER_GOLD,
            relief=tk.FLAT,
            padx=10,
            pady=10,
            yscrollcommand=in_scroll.set,
        )
        self.article_text.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        in_scroll.config(command=self.article_text.yview)

        self.investigate_btn = self._make_btn(
            left,
            "🔍 INVESTIGATE EVIDENCE",
            AMBER_GOLD,
            AMBER_HOVER,
            self._start_investigation,
            padx=14,
            pady=11,
            font=("Segoe UI", 11, "bold"),
            fg="#121113",
        )
        self.investigate_btn.pack(fill=tk.X)

        # Right Panel: Case Dossier
        right = tk.Frame(body, bg=BG_DESK, padx=14, pady=12, highlightbackground=BORDER_NOIR, highlightthickness=1)
        right.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        # Verdict Card
        verdict_card = tk.Frame(right, bg=BG_PAPER, padx=14, pady=10, highlightbackground=BORDER_NOIR, highlightthickness=1)
        verdict_card.pack(fill=tk.X, pady=(0, 10))

        self.verdict_var = tk.StringVar(value="🕵️ AWAITING EVIDENCE")
        self.verdict_label = tk.Label(
            verdict_card,
            textvariable=self.verdict_var,
            font=("Segoe UI", 15, "bold"),
            fg=AMBER_GOLD,
            bg=BG_PAPER,
        )
        self.verdict_label.pack(anchor="w")

        self.score_var = tk.StringVar(value="Credibility Score: -- / 100")
        tk.Label(
            verdict_card,
            textvariable=self.score_var,
            font=("Segoe UI", 10, "bold"),
            fg=TEXT_IVORY,
            bg=BG_PAPER,
        ).pack(anchor="w", pady=(2, 4))

        self.score_bar = ttk.Progressbar(verdict_card, mode="determinate", maximum=100, style="Noir.Horizontal.TProgressbar")
        self.score_bar.pack(fill=tk.X, pady=(0, 4))

        self.engine_used_var = tk.StringVar(value="")
        tk.Label(
            verdict_card,
            textvariable=self.engine_used_var,
            font=("Segoe UI", 8, "italic"),
            fg=TEXT_SMOKE,
            bg=BG_PAPER,
        ).pack(anchor="w")

        # Dossier Text Area
        out_wrap = tk.Frame(right, bg=BG_PAPER)
        out_wrap.pack(fill=tk.BOTH, expand=True)

        out_scroll = ttk.Scrollbar(out_wrap)
        out_scroll.pack(side=tk.RIGHT, fill=tk.Y)

        self.dossier_text = tk.Text(
            out_wrap,
            wrap=tk.WORD,
            font=("Segoe UI", 10),
            bg=BG_PAPER,
            fg=TEXT_IVORY,
            relief=tk.FLAT,
            padx=12,
            pady=10,
            yscrollcommand=out_scroll.set,
            state=tk.DISABLED,
        )
        self.dossier_text.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        out_scroll.config(command=self.dossier_text.yview)

        self.dossier_text.tag_configure("heading", foreground=AMBER_GOLD, font=("Segoe UI", 10, "bold"))
        self.dossier_text.tag_configure("red_flag", foreground="#ff7b7b")
        self.dossier_text.tag_configure("trust_signal", foreground="#6fe3cf")
        self.dossier_text.tag_configure("neutral", foreground=TEXT_SMOKE)

        # Export row
        exp_row = tk.Frame(right, bg=BG_DESK, pady=8)
        exp_row.pack(fill=tk.X)

        self._make_btn(exp_row, "📋 Copy Dossier", EMERALD, "#21867a", self._copy_dossier, padx=10, pady=6).pack(side=tk.LEFT, padx=(0, 6))
        self._make_btn(exp_row, "💾 Export TXT", SLATE, "#333f52", self._export_txt, padx=10, pady=6).pack(side=tk.LEFT, padx=6)
        self._make_btn(exp_row, "📊 Export CSV History", SLATE, "#333f52", self._export_csv, padx=10, pady=6).pack(side=tk.LEFT, padx=6)

        # ---- Footer Status ----
        footer = tk.Frame(self.root, bg=BG_CHARCOAL, padx=18, pady=8)
        footer.pack(fill=tk.X)

        self.status_var = tk.StringVar(value="🕵️ Ready — Paste any news article or click 'Load Sample Case' to begin.")
        tk.Label(footer, textvariable=self.status_var, font=("Segoe UI", 9), fg=TEXT_SMOKE, bg=BG_CHARCOAL).pack(side=tk.LEFT)

        self.progress = ttk.Progressbar(footer, mode="indeterminate", length=180, style="Noir.Horizontal.TProgressbar")
        self.progress.pack(side=tk.RIGHT)

    @staticmethod
    def _make_btn(parent, text, bg, active_bg, command, padx=10, pady=6, font=("Segoe UI", 9, "bold"), fg="white"):
        return tk.Button(
            parent,
            text=text,
            bg=bg,
            activebackground=active_bg,
            fg=fg,
            activeforeground=fg,
            font=font,
            relief=tk.FLAT,
            padx=padx,
            pady=pady,
            cursor="hand2",
            command=command,
        )

    def _refresh_key_badge(self) -> None:
        if get_api_key():
            self.key_badge.config(text="🌐 Online Key Ready", bg=EMERALD)
        else:
            self.key_badge.config(text="🔌 Offline Mode (No Key)", bg="#5e4632")

    def _paste_clipboard(self) -> None:
        try:
            clip = self.root.clipboard_get()
            if clip:
                self.article_text.delete("1.0", tk.END)
                self.article_text.insert("1.0", clip)
                self.status_var.set("📋 Pasted text from clipboard.")
        except Exception:
            self.status_var.set("⚠️ Clipboard is empty or contains non-text data.")

    def _load_sample(self) -> None:
        title, body = SAMPLE_CASES[self._sample_idx % len(SAMPLE_CASES)]
        self._sample_idx += 1
        self.headline_entry.delete(0, tk.END)
        self.headline_entry.insert(0, title)
        self.article_text.delete("1.0", tk.END)
        self.article_text.insert("1.0", body)
        self.status_var.set("🧪 Loaded sample case — click INVESTIGATE EVIDENCE!")

    def _clear_all(self) -> None:
        self.headline_entry.delete(0, tk.END)
        self.article_text.delete("1.0", tk.END)
        self.verdict_var.set("🕵️ AWAITING EVIDENCE")
        self.verdict_label.config(fg=AMBER_GOLD)
        self.score_var.set("Credibility Score: -- / 100")
        self.score_bar["value"] = 0
        self.engine_used_var.set("")
        self.dossier_text.config(state=tk.NORMAL)
        self.dossier_text.delete("1.0", tk.END)
        self.dossier_text.config(state=tk.DISABLED)
        self.status_var.set("🧹 Desk cleared.")

    def _set_busy(self, busy: bool, msg: str = "") -> None:
        self.busy = busy
        state = tk.DISABLED if busy else tk.NORMAL
        self.investigate_btn.config(state=state)
        self.offline_btn.config(state=state)
        if busy:
            self.progress.start(12)
        else:
            self.progress.stop()
        if msg:
            self.status_var.set(msg)

    def _start_investigation(self) -> None:
        if self.busy:
            return
        headline = self.headline_entry.get().strip()
        body = self.article_text.get("1.0", tk.END).strip()
        if not headline and not body:
            messagebox.showinfo("The Detective", "Please paste a headline or article to investigate!")
            return

        engine_mode = ENGINE_LABELS[self.engine_var.get()]
        self._set_busy(True, "🔍 Inspecting linguistic clues & credibility signals...")

        def _worker():
            try:
                report = self.engine.investigate(
                    text=body,
                    headline=headline,
                    engine=engine_mode,
                    progress_cb=lambda m: self.ui_queue.put(("status", f"🔍 {m}")),
                )
                self.ui_queue.put(("report", report))
            except Exception as exc:
                self.ui_queue.put(("error", str(exc)))

        threading.Thread(target=_worker, daemon=True).start()

    def _start_prepare_offline(self) -> None:
        if self.busy:
            return
        ok = messagebox.askyesno(
            "Download Offline AI Model",
            "The Detective will download and cache the local RoBERTa fake-news classifier (~500 MB) "
            "so neural classification works 100% offline with zero internet.\n\n"
            "(Note: Forensic linguistic analysis already works offline right now!) Continue?",
        )
        if not ok:
            return
        self._set_busy(True, "📦 Downloading local RoBERTa fake-news classifier...")

        def _worker():
            try:
                msg = self.engine.prepare_offline_model(progress_cb=lambda m: self.ui_queue.put(("status", f"📦 {m}")))
                self.ui_queue.put(("offline_ready", msg))
            except Exception as exc:
                self.ui_queue.put(("error", f"Offline model download failed: {exc}"))

        threading.Thread(target=_worker, daemon=True).start()

    def _poll_queue(self) -> None:
        try:
            while True:
                kind, payload = self.ui_queue.get_nowait()
                if kind == "status":
                    self.status_var.set(str(payload))
                elif kind == "report":
                    report: CaseReport = payload  # type: ignore[assignment]
                    self.case_history.append(report)
                    self.history_count_var.set(f"📁 Cases logged: {len(self.case_history)}")
                    self._render_report(report)
                    self._set_busy(False, f"✅ Case closed — Verdict: {report.verdict} ({report.credibility_score}/100).")
                elif kind == "offline_ready":
                    self._set_busy(False, f"✅ {payload}")
                    messagebox.showinfo("The Detective — Offline Ready", f"{payload}\n\nYou can now investigate 100% offline!")
                elif kind == "error":
                    self._set_busy(False, f"⚠️ {payload}")
                    messagebox.showerror("The Detective Error", str(payload))
        except queue.Empty:
            pass
        self.root.after(100, self._poll_queue)

    def _render_report(self, report: CaseReport) -> None:
        if report.verdict == "LIKELY REAL":
            self.verdict_var.set(f"✅ {report.verdict}")
            self.verdict_label.config(fg=EMERALD)
        elif report.verdict == "LIKELY FAKE":
            self.verdict_var.set(f"🚨 {report.verdict}")
            self.verdict_label.config(fg=CRIMSON)
        else:
            self.verdict_var.set(f"⚠️ {report.verdict}")
            self.verdict_label.config(fg=AMBER_GOLD)

        self.score_var.set(f"Credibility Score: {report.credibility_score} / 100")
        self.score_bar["value"] = report.credibility_score
        self.engine_used_var.set(f"Engine: {report.engine_used}  •  {report.timestamp}")

        self.dossier_text.config(state=tk.NORMAL)
        self.dossier_text.delete("1.0", tk.END)

        if report.warnings:
            for w in report.warnings:
                self.dossier_text.insert(tk.END, f"ℹ️ {w}\n", "neutral")
            self.dossier_text.insert(tk.END, "\n")

        self.dossier_text.insert(tk.END, "CASE SUMMARY\n", "heading")
        self.dossier_text.insert(tk.END, report.summary + "\n\n")

        self.dossier_text.insert(tk.END, "EVIDENCE & FORENSIC CLUES\n", "heading")
        for clue in report.clues:
            icon = "🚩" if clue.kind == "red_flag" else ("🟢" if clue.kind == "trust_signal" else "⚪")
            self.dossier_text.insert(tk.END, f"{icon} {clue.title}: {clue.detail}\n", clue.kind)

        self.dossier_text.insert(tk.END, "\nRECOMMENDED VERIFICATION STEPS\n", "heading")
        for tip in report.verification_tips:
            self.dossier_text.insert(tk.END, f"• {tip}\n")

        self.dossier_text.config(state=tk.DISABLED)

    def _copy_dossier(self) -> None:
        content = self.dossier_text.get("1.0", tk.END).strip()
        if not content:
            return
        self.root.clipboard_clear()
        self.root.clipboard_append(f"{self.verdict_var.get()} ({self.score_var.get()})\n\n{content}")
        self.status_var.set("📋 Case dossier copied to clipboard!")

    def _export_txt(self) -> None:
        if not self.case_history:
            messagebox.showinfo("The Detective", "Investigate at least one article first.")
            return
        dest = filedialog.asksaveasfilename(
            title="Export Case Dossier (TXT)",
            defaultextension=".txt",
            initialfile=f"detective_case_{datetime.now():%Y%m%d_%H%M%S}.txt",
            filetypes=[("Text Files", "*.txt"), ("Markdown Files", "*.md"), ("All Files", "*.*")],
        )
        if dest:
            export_cases_txt([self.case_history[-1]], dest)
            self.status_var.set(f"💾 Saved case dossier to {Path(dest).name}")

    def _export_csv(self) -> None:
        if not self.case_history:
            messagebox.showinfo("The Detective", "Investigate at least one article first.")
            return
        dest = filedialog.asksaveasfilename(
            title="Export Case History (CSV)",
            defaultextension=".csv",
            initialfile=f"detective_history_{datetime.now():%Y%m%d_%H%M%S}.csv",
            filetypes=[("CSV Files", "*.csv"), ("All Files", "*.*")],
        )
        if dest:
            export_cases_csv(self.case_history, dest)
            self.status_var.set(f"📊 Exported {len(self.case_history)} case(s) to {Path(dest).name}")

    def _open_api_key_dialog(self) -> None:
        win = tk.Toplevel(self.root)
        win.title("🔑 The Detective — Online Gemini API Key Setup")
        win.geometry("480x235")
        win.configure(bg=BG_DESK)
        win.transient(self.root)
        win.grab_set()

        tk.Label(win, text="Optional: Google Gemini API Key (Online Mode)", font=("Segoe UI", 12, "bold"), fg=AMBER_GOLD, bg=BG_DESK).pack(pady=(14, 4))
        tk.Label(
            win,
            text="Online mode adds deep AI reasoning for English & Arabic articles.\nLeave empty to run 100% Offline!",
            font=("Segoe UI", 9),
            fg=TEXT_SMOKE,
            bg=BG_DESK,
            justify=tk.CENTER,
        ).pack(pady=(0, 10))

        key_var = tk.StringVar(value=get_api_key())
        tk.Entry(win, textvariable=key_var, width=52, show="•", bg=BG_PAPER, fg=TEXT_IVORY, insertbackground=AMBER_GOLD, relief=tk.FLAT, font=("Segoe UI", 10)).pack(pady=6, ipady=5)

        link = tk.Label(win, text="🌐 Get a free Gemini API key from Google AI Studio", font=("Segoe UI", 9, "underline"), fg="#6ec1e4", bg=BG_DESK, cursor="hand2")
        link.pack(pady=(2, 12))
        link.bind("<Button-1>", lambda _e: webbrowser.open("https://aistudio.google.com/apikey"))

        row = tk.Frame(win, bg=BG_DESK)
        row.pack()

        def _save():
            save_api_key(key_var.get())
            self._refresh_key_badge()
            win.destroy()
            self.status_var.set("🔑 API key settings updated.")

        self._make_btn(row, "💾 Save Key", EMERALD, "#21867a", _save, padx=16, pady=6).pack(side=tk.LEFT, padx=6)
        self._make_btn(row, "Cancel", "#49424b", "#363138", win.destroy, padx=14, pady=6).pack(side=tk.LEFT, padx=6)


def main() -> None:
    root = tk.Tk()
    TheDetectiveApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
