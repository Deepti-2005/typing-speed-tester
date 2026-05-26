"""
Typing Speed Tester — GUI Version (Tkinter)
============================================
A full-featured desktop application measuring typing speed and accuracy with:
  - Real-time character-level highlighting (green = correct, red = wrong)
  - WPM & accuracy displayed live while typing
  - Difficulty selector
  - Performance history saved to JSON
  - Leaderboard window
  - AI-style weak-key suggestions panel

Author : Senior Python / AI-ML Engineer
Requirements: Python 3.9+ (Tkinter is part of the standard library)

Run:
    python typing_tester_gui.py
"""

import tkinter as tk
from tkinter import ttk, messagebox, font as tkfont
import time
import json
import random
import os
from datetime import datetime
from collections import Counter


# ---------------------------------------------------------------------------
# SENTENCE BANK
# ---------------------------------------------------------------------------

SENTENCES: dict[str, list[str]] = {
    "easy": [
        "the cat sat on the mat",
        "she sells sea shells by the sea shore",
        "a quick brown fox jumps over the lazy dog",
        "the sun sets in the west every evening",
        "birds fly high in the clear blue sky",
    ],
    "medium": [
        "Python is a versatile and powerful programming language used worldwide",
        "Artificial intelligence is transforming the way we interact with technology",
        "The human brain processes information faster than any computer ever built",
        "Consistent practice is the key to mastering any new skill over time",
        "Software engineers write clean and maintainable code to solve real problems",
    ],
    "hard": [
        "Cryptographic algorithms ensure data integrity through complex mathematical operations",
        "The Byzantine fault-tolerant consensus protocol guarantees agreement in distributed systems",
        "Polymorphism and encapsulation are fundamental principles of object-oriented programming paradigms",
        "Asymptotic complexity analysis helps engineers evaluate algorithm efficiency across varying input sizes",
        "Quantum entanglement demonstrates non-local correlations that challenge classical physics interpretations",
    ],
}

HISTORY_FILE = "typing_history.json"

# Colour scheme
COLORS = {
    "bg":        "#0f1117",
    "panel":     "#1a1d27",
    "card":      "#22263a",
    "accent":    "#7c6af7",
    "accent2":   "#4ecdc4",
    "correct":   "#2ecc71",
    "wrong":     "#e74c3c",
    "pending":   "#8892b0",
    "text":      "#ccd6f6",
    "muted":     "#495670",
    "white":     "#ffffff",
    "yellow":    "#f1c40f",
}


# ---------------------------------------------------------------------------
# PURE LOGIC (reused from CLI module)
# ---------------------------------------------------------------------------

def generate_sentence(difficulty: str = "medium") -> str:
    """Return a random sentence for the given difficulty."""
    d = difficulty.lower()
    return random.choice(SENTENCES.get(d, SENTENCES["medium"]))


def calculate_wpm(typed_text: str, elapsed_seconds: float) -> float:
    """WPM = (len(typed) / 5) / (elapsed / 60)."""
    if elapsed_seconds <= 0:
        return 0.0
    return round((len(typed_text) / 5.0) / (elapsed_seconds / 60.0), 1)


def calculate_accuracy(original: str, typed: str) -> float:
    """Accuracy = correct_chars / total_original_chars * 100."""
    if not original:
        return 0.0
    correct = sum(1 for o, t in zip(original, typed) if o == t)
    return round((correct / len(original)) * 100, 1)


def compare_text(original: str, typed: str) -> list[tuple[str, str]]:
    """
    Returns list of (char, status) where status ∈ {'correct','wrong','pending'}.
    """
    result = []
    for i, ch in enumerate(original):
        if i < len(typed):
            status = "correct" if typed[i] == ch else "wrong"
        else:
            status = "pending"
        result.append((ch, status))
    return result


def analyse_mistakes(original: str, typed: str) -> dict:
    """Identify mistyped chars and produce suggestions."""
    wrong_pairs = [
        (original[i], typed[i])
        for i in range(min(len(original), len(typed)))
        if original[i] != typed[i]
    ]
    weak_keys = Counter(e for e, _ in wrong_pairs)
    suggestions = []
    if not wrong_pairs:
        suggestions.append("🎉 Perfect accuracy! No mistakes.")
    else:
        for key, cnt in weak_keys.most_common(3):
            suggestions.append(
                f"• Mistyped '{key}' {cnt}×  — practise words with '{key}'"
            )
        if len(typed) < len(original):
            suggestions.append(
                f"• Stopped {len(original)-len(typed)} chars short — finish the sentence"
            )
    return {"wrong_pairs": wrong_pairs, "weak_keys": dict(weak_keys),
            "suggestions": suggestions}


# ---------------------------------------------------------------------------
# HISTORY
# ---------------------------------------------------------------------------

def load_history() -> list[dict]:
    if not os.path.exists(HISTORY_FILE):
        return []
    with open(HISTORY_FILE, "r", encoding="utf-8") as f:
        try:
            return json.load(f)
        except json.JSONDecodeError:
            return []


def save_history(record: dict) -> None:
    history = load_history()
    history.append(record)
    with open(HISTORY_FILE, "w", encoding="utf-8") as f:
        json.dump(history, f, indent=2)


# ---------------------------------------------------------------------------
# GUI APPLICATION
# ---------------------------------------------------------------------------

class TypingTesterApp(tk.Tk):
    """Main Tkinter application window for the Typing Speed Tester."""

    def __init__(self):
        super().__init__()
        self.title("⌨️  Typing Speed Tester")
        self.geometry("900x680")
        self.resizable(True, True)
        self.configure(bg=COLORS["bg"])

        # State
        self._sentence: str = ""
        self._start_time: float | None = None
        self._test_active: bool = False
        self._live_job: str | None = None   # after() job id

        # Font definitions
        self._f_mono   = tkfont.Font(family="Courier New",  size=15, weight="bold")
        self._f_label  = tkfont.Font(family="Helvetica",    size=11)
        self._f_big    = tkfont.Font(family="Helvetica",    size=26, weight="bold")
        self._f_small  = tkfont.Font(family="Helvetica",    size=10)
        self._f_title  = tkfont.Font(family="Helvetica",    size=18, weight="bold")

        self._build_ui()
        self._load_new_sentence()

    # ------------------------------------------------------------------
    # UI CONSTRUCTION
    # ------------------------------------------------------------------

    def _build_ui(self) -> None:
        """Build all widgets."""

        # ── Title bar ──────────────────────────────────────────────────
        top = tk.Frame(self, bg=COLORS["bg"], pady=16)
        top.pack(fill="x", padx=30)

        tk.Label(
            top, text="⌨️  Typing Speed Tester",
            font=self._f_title, fg=COLORS["accent"], bg=COLORS["bg"]
        ).pack(side="left")

        tk.Button(
            top, text="🏆 Leaderboard",
            font=self._f_small, bg=COLORS["card"], fg=COLORS["yellow"],
            relief="flat", padx=10, pady=5, cursor="hand2",
            command=self._show_leaderboard
        ).pack(side="right")

        # ── Difficulty selector ────────────────────────────────────────
        ctrl = tk.Frame(self, bg=COLORS["panel"], pady=10)
        ctrl.pack(fill="x", padx=30, pady=(0, 8))

        tk.Label(ctrl, text="Difficulty:", font=self._f_label,
                 fg=COLORS["text"], bg=COLORS["panel"]).pack(side="left", padx=8)

        self._difficulty = tk.StringVar(value="medium")
        for val in ("easy", "medium", "hard"):
            rb = tk.Radiobutton(
                ctrl, text=val.capitalize(), variable=self._difficulty,
                value=val, font=self._f_small, bg=COLORS["panel"],
                fg=COLORS["text"], selectcolor=COLORS["card"],
                activebackground=COLORS["panel"], activeforeground=COLORS["accent"],
                command=self._load_new_sentence
            )
            rb.pack(side="left", padx=6)

        tk.Button(
            ctrl, text="↻ New Sentence",
            font=self._f_small, bg=COLORS["accent"], fg=COLORS["white"],
            relief="flat", padx=10, pady=4, cursor="hand2",
            command=self._load_new_sentence
        ).pack(side="right", padx=8)

        # ── Sentence display (character tags) ─────────────────────────
        sent_frame = tk.Frame(self, bg=COLORS["card"], padx=16, pady=14)
        sent_frame.pack(fill="x", padx=30, pady=4)

        tk.Label(sent_frame, text="Target Sentence",
                 font=self._f_small, fg=COLORS["muted"],
                 bg=COLORS["card"]).pack(anchor="w")

        self._sent_text = tk.Text(
            sent_frame, font=self._f_mono, height=3,
            bg=COLORS["card"], fg=COLORS["pending"],
            wrap="word", relief="flat", state="disabled",
            spacing1=4, spacing2=2
        )
        self._sent_text.pack(fill="x")

        # Tag configs for highlighting
        self._sent_text.tag_configure("correct", foreground=COLORS["correct"])
        self._sent_text.tag_configure("wrong",
                                      foreground=COLORS["wrong"],
                                      background="#3d1a1a")
        self._sent_text.tag_configure("pending", foreground=COLORS["pending"])
        self._sent_text.tag_configure("cursor",
                                      background=COLORS["accent"],
                                      foreground=COLORS["white"])

        # ── Input area ────────────────────────────────────────────────
        inp_frame = tk.Frame(self, bg=COLORS["bg"], pady=4)
        inp_frame.pack(fill="x", padx=30)

        tk.Label(inp_frame, text="Your Input",
                 font=self._f_small, fg=COLORS["muted"],
                 bg=COLORS["bg"]).pack(anchor="w")

        self._input_var = tk.StringVar()
        self._input_var.trace_add("write", self._on_type)

        self._input_box = tk.Entry(
            inp_frame, textvariable=self._input_var,
            font=self._f_mono, bg=COLORS["card"], fg=COLORS["white"],
            insertbackground=COLORS["accent"], relief="flat",
            highlightthickness=2, highlightcolor=COLORS["accent"],
            highlightbackground=COLORS["muted"]
        )
        self._input_box.pack(fill="x", ipady=8)
        self._input_box.bind("<Return>", self._on_submit)

        # ── Live stats bar ─────────────────────────────────────────────
        stats_bar = tk.Frame(self, bg=COLORS["panel"], pady=10)
        stats_bar.pack(fill="x", padx=30, pady=8)

        self._wpm_var      = tk.StringVar(value="0")
        self._acc_var      = tk.StringVar(value="100")
        self._time_var     = tk.StringVar(value="0.0 s")
        self._chars_var    = tk.StringVar(value="0 / 0")

        for label, var, icon in (
            ("WPM",      self._wpm_var,   "🚀"),
            ("Accuracy", self._acc_var,   "🎯"),
            ("Time",     self._time_var,  "⏱"),
            ("Chars",    self._chars_var, "🔡"),
        ):
            card = tk.Frame(stats_bar, bg=COLORS["card"],
                            padx=20, pady=8, relief="flat")
            card.pack(side="left", expand=True, fill="both", padx=6)
            tk.Label(card, text=f"{icon} {label}",
                     font=self._f_small, fg=COLORS["muted"],
                     bg=COLORS["card"]).pack()
            tk.Label(card, textvariable=var,
                     font=self._f_big, fg=COLORS["accent2"],
                     bg=COLORS["card"]).pack()

        # ── Action buttons ─────────────────────────────────────────────
        btn_row = tk.Frame(self, bg=COLORS["bg"], pady=4)
        btn_row.pack()

        self._submit_btn = tk.Button(
            btn_row, text="✅  Submit (or press Enter)",
            font=self._f_label, bg=COLORS["accent"], fg=COLORS["white"],
            relief="flat", padx=20, pady=8, cursor="hand2",
            command=self._on_submit
        )
        self._submit_btn.pack(side="left", padx=6)

        tk.Button(
            btn_row, text="🔄  Reset",
            font=self._f_label, bg=COLORS["muted"], fg=COLORS["white"],
            relief="flat", padx=20, pady=8, cursor="hand2",
            command=self._reset
        ).pack(side="left", padx=6)

        # ── Suggestions / result panel ─────────────────────────────────
        self._result_frame = tk.Frame(self, bg=COLORS["panel"],
                                      padx=16, pady=12)
        self._result_frame.pack(fill="both", expand=True, padx=30, pady=(4, 16))

        tk.Label(self._result_frame, text="💡 Analysis & Suggestions",
                 font=self._f_label, fg=COLORS["accent"],
                 bg=COLORS["panel"]).pack(anchor="w")

        self._result_text = tk.Text(
            self._result_frame, font=self._f_small, height=5,
            bg=COLORS["panel"], fg=COLORS["text"],
            wrap="word", relief="flat", state="disabled"
        )
        self._result_text.pack(fill="both", expand=True)

    # ------------------------------------------------------------------
    # SENTENCE LOADING
    # ------------------------------------------------------------------

    def _load_new_sentence(self) -> None:
        """Pick a new sentence and reset the test."""
        self._sentence = generate_sentence(self._difficulty.get())
        self._reset()
        self._render_sentence()

    def _render_sentence(self, typed: str = "") -> None:
        """Re-render the sentence with colour-coded character tags."""
        comparison = compare_text(self._sentence, typed)
        self._sent_text.configure(state="normal")
        self._sent_text.delete("1.0", "end")
        for i, (ch, status) in enumerate(comparison):
            self._sent_text.insert("end", ch, (status,))
        self._sent_text.configure(state="disabled")

    # ------------------------------------------------------------------
    # EVENT HANDLERS
    # ------------------------------------------------------------------

    def _on_type(self, *_) -> None:
        """Called on every keystroke in the input box."""
        typed = self._input_var.get()

        # Start timer on first character
        if not self._test_active and typed:
            self._start_time = time.time()
            self._test_active = True
            self._tick()

        # Real-time highlight update
        self._render_sentence(typed)

        # Live stats
        if self._test_active and self._start_time:
            elapsed = time.time() - self._start_time
            wpm = calculate_wpm(typed, elapsed)
            acc = calculate_accuracy(self._sentence, typed)
            self._wpm_var.set(str(wpm))
            self._acc_var.set(f"{acc}%")
            self._chars_var.set(f"{len(typed)} / {len(self._sentence)}")

        # Auto-submit when sentence is completed
        if len(typed) >= len(self._sentence):
            self._on_submit()

    def _tick(self) -> None:
        """Update the timer label every 100 ms."""
        if self._test_active and self._start_time:
            elapsed = time.time() - self._start_time
            self._time_var.set(f"{elapsed:.1f}s")
            self._live_job = self.after(100, self._tick)

    def _on_submit(self, _event=None) -> None:
        """Finalise the test and display results."""
        if not self._test_active:
            return
        if self._live_job:
            self.after_cancel(self._live_job)
            self._live_job = None

        typed   = self._input_var.get()
        elapsed = time.time() - (self._start_time or time.time())
        self._test_active = False

        # Edge cases
        if not typed.strip():
            messagebox.showwarning("Empty Input", "Please type something first.")
            return
        if elapsed < 0.5:
            messagebox.showwarning("Too Fast", "Are you sure you typed that?")
            return

        # Final calculations
        wpm      = calculate_wpm(typed, elapsed)
        acc      = calculate_accuracy(self._sentence, typed)
        analysis = analyse_mistakes(self._sentence, typed)

        # Update stats
        self._wpm_var.set(str(wpm))
        self._acc_var.set(f"{acc}%")
        self._time_var.set(f"{elapsed:.1f}s")
        self._chars_var.set(f"{len(typed)} / {len(self._sentence)}")
        self._render_sentence(typed)

        # Show suggestions
        self._show_suggestions(wpm, acc, elapsed, analysis)

        # Disable input
        self._input_box.configure(state="disabled")

        # Save to history
        save_history({
            "timestamp":       datetime.now().strftime("%Y-%m-%d %H:%M"),
            "difficulty":      self._difficulty.get(),
            "wpm":             wpm,
            "accuracy":        acc,
            "elapsed_seconds": round(elapsed, 2),
            "sentence":        self._sentence,
        })

    def _reset(self) -> None:
        """Reset test state without changing the sentence."""
        if self._live_job:
            self.after_cancel(self._live_job)
            self._live_job = None
        self._start_time  = None
        self._test_active = False
        self._input_var.set("")
        self._input_box.configure(state="normal")
        self._input_box.focus_set()
        self._wpm_var.set("0")
        self._acc_var.set("100%")
        self._time_var.set("0.0s")
        self._chars_var.set(f"0 / {len(self._sentence)}")
        self._render_sentence()
        self._clear_suggestions()

    # ------------------------------------------------------------------
    # RESULT DISPLAY
    # ------------------------------------------------------------------

    def _show_suggestions(self, wpm: float, acc: float,
                          elapsed: float, analysis: dict) -> None:
        """Populate the suggestions text box."""
        self._result_text.configure(state="normal")
        self._result_text.delete("1.0", "end")

        lines = [
            f"✅  Test complete!  WPM: {wpm}  |  Accuracy: {acc}%  "
            f"|  Time: {elapsed:.2f}s",
            "",
        ]
        lines += analysis["suggestions"]

        if analysis["wrong_pairs"]:
            wrong_str = ", ".join(
                f"'{e}'→'{g}'" for e, g in analysis["wrong_pairs"][:10]
            )
            if len(analysis["wrong_pairs"]) > 10:
                wrong_str += " …"
            lines.append(f"\nMistyped chars: {wrong_str}")

        self._result_text.insert("end", "\n".join(lines))
        self._result_text.configure(state="disabled")

    def _clear_suggestions(self) -> None:
        self._result_text.configure(state="normal")
        self._result_text.delete("1.0", "end")
        self._result_text.configure(state="disabled")

    # ------------------------------------------------------------------
    # LEADERBOARD WINDOW
    # ------------------------------------------------------------------

    def _show_leaderboard(self) -> None:
        """Open a top-level window displaying the leaderboard."""
        history = load_history()
        win = tk.Toplevel(self)
        win.title("🏆 Leaderboard")
        win.geometry("600x400")
        win.configure(bg=COLORS["bg"])
        win.grab_set()

        tk.Label(win, text="🏆  Top Scores",
                 font=self._f_title, fg=COLORS["yellow"],
                 bg=COLORS["bg"]).pack(pady=12)

        if not history:
            tk.Label(win, text="No history yet. Complete a test!",
                     font=self._f_label, fg=COLORS["muted"],
                     bg=COLORS["bg"]).pack(pady=40)
            return

        cols = ("Rank", "Date", "Difficulty", "WPM", "Accuracy")
        tree = ttk.Treeview(win, columns=cols, show="headings", height=15)

        style = ttk.Style()
        style.theme_use("clam")
        style.configure("Treeview",
                        background=COLORS["card"],
                        foreground=COLORS["text"],
                        fieldbackground=COLORS["card"],
                        rowheight=26)
        style.configure("Treeview.Heading",
                        background=COLORS["panel"],
                        foreground=COLORS["accent"],
                        font=("Helvetica", 10, "bold"))

        for col in cols:
            tree.heading(col, text=col)
            tree.column(col, width=100, anchor="center")

        sorted_h = sorted(history, key=lambda r: r.get("wpm", 0), reverse=True)
        for rank, entry in enumerate(sorted_h[:15], 1):
            tree.insert("", "end", values=(
                rank,
                entry.get("timestamp", ""),
                entry.get("difficulty", ""),
                entry.get("wpm", 0),
                f"{entry.get('accuracy', 0)}%",
            ))

        tree.pack(fill="both", expand=True, padx=16, pady=8)


# ---------------------------------------------------------------------------
# ENTRY POINT
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    app = TypingTesterApp()
    app.mainloop()
