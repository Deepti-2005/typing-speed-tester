"""
Typing Speed Tester — CLI Version
==================================
A command-line application that measures typing speed (WPM) and accuracy.

Features:
  - Difficulty levels (easy / medium / hard)
  - Real-time WPM & accuracy after each test
  - Performance history saved to JSON
  - Leaderboard (top 10 scores)
  - AI-style weak-key analysis & improvement suggestions

Author : Senior Python / AI-ML Engineer
"""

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


# ---------------------------------------------------------------------------
# CORE LOGIC FUNCTIONS
# ---------------------------------------------------------------------------

def generate_sentence(difficulty: str = "medium") -> str:
    """
    Return a random sentence for the given difficulty level.

    Args:
        difficulty: One of 'easy', 'medium', or 'hard'.

    Returns:
        A randomly chosen sentence string.
    """
    difficulty = difficulty.lower()
    if difficulty not in SENTENCES:
        difficulty = "medium"
    return random.choice(SENTENCES[difficulty])


def calculate_wpm(typed_text: str, elapsed_seconds: float) -> float:
    """
    Calculate Words Per Minute (WPM).

    WPM = (number of words typed) / (elapsed time in minutes)
    A "word" is defined as 5 characters (standard WPM convention).

    Args:
        typed_text:      The text the user typed.
        elapsed_seconds: How long the user took (seconds).

    Returns:
        WPM as a float, or 0.0 if elapsed time is effectively zero.
    """
    if elapsed_seconds <= 0:
        return 0.0
    minutes = elapsed_seconds / 60.0
    # Standard: every 5 chars == 1 word
    word_count = len(typed_text) / 5.0
    return round(word_count / minutes, 2)


def calculate_accuracy(original: str, typed: str) -> float:
    """
    Calculate accuracy as the percentage of correctly typed characters.

    Accuracy = (correct characters / total characters in original) × 100

    Args:
        original: The reference sentence.
        typed:    The user's input.

    Returns:
        Accuracy percentage (0.0 – 100.0).
    """
    if not original:
        return 0.0

    correct = sum(
        1 for o, t in zip(original, typed) if o == t
    )
    return round((correct / len(original)) * 100, 2)


def compare_text(original: str, typed: str) -> list[tuple[str, bool]]:
    """
    Character-by-character comparison between original and typed text.

    Args:
        original: The reference sentence.
        typed:    The user's input.

    Returns:
        A list of (character, is_correct) tuples covering the full
        length of the original sentence.
    """
    result: list[tuple[str, bool]] = []
    for i, orig_char in enumerate(original):
        if i < len(typed):
            result.append((orig_char, typed[i] == orig_char))
        else:
            result.append((orig_char, False))  # missing characters
    return result


# ---------------------------------------------------------------------------
# ANALYSIS & SUGGESTIONS
# ---------------------------------------------------------------------------

def analyse_mistakes(original: str, typed: str) -> dict:
    """
    Identify mistyped characters and produce improvement suggestions.

    Args:
        original: Reference sentence.
        typed:    User's typed text.

    Returns:
        A dict containing:
          - 'wrong_pairs': list of (expected, got) tuples
          - 'weak_keys':   Counter of frequently mistyped expected keys
          - 'suggestions': list of human-readable suggestion strings
    """
    wrong_pairs: list[tuple[str, str]] = []
    for i, orig_char in enumerate(original):
        if i < len(typed) and typed[i] != orig_char:
            wrong_pairs.append((orig_char, typed[i]))

    weak_keys: Counter = Counter(exp for exp, _ in wrong_pairs)
    suggestions: list[str] = []

    if not wrong_pairs:
        suggestions.append("Perfect typing! No mistakes detected.")
    else:
        for key, count in weak_keys.most_common(3):
            suggestions.append(
                f"  • You mistyped '{key}' {count} time(s). "
                f"Practice words containing '{key}'."
            )
        if len(typed) < len(original):
            missing = len(original) - len(typed)
            suggestions.append(
                f"  • You stopped {missing} character(s) short — "
                "try to type the full sentence."
            )

    return {
        "wrong_pairs": wrong_pairs,
        "weak_keys": dict(weak_keys),
        "suggestions": suggestions,
    }


# ---------------------------------------------------------------------------
# HISTORY & LEADERBOARD
# ---------------------------------------------------------------------------

def load_history() -> list[dict]:
    """Load performance history from the JSON file."""
    if not os.path.exists(HISTORY_FILE):
        return []
    with open(HISTORY_FILE, "r", encoding="utf-8") as fh:
        try:
            return json.load(fh)
        except json.JSONDecodeError:
            return []


def save_history(record: dict) -> None:
    """
    Append a new performance record to the JSON history file.

    Args:
        record: A dict with keys: timestamp, difficulty, wpm, accuracy,
                elapsed_seconds, sentence.
    """
    history = load_history()
    history.append(record)
    with open(HISTORY_FILE, "w", encoding="utf-8") as fh:
        json.dump(history, fh, indent=2)


def show_leaderboard(top_n: int = 10) -> None:
    """
    Print the top-N scores sorted by WPM descending.

    Args:
        top_n: How many entries to display.
    """
    history = load_history()
    if not history:
        print("\n  No history yet. Complete a test first!\n")
        return

    sorted_history = sorted(history, key=lambda r: r.get("wpm", 0), reverse=True)
    print("\n" + "=" * 58)
    print(f"{'🏆  LEADERBOARD — TOP ' + str(top_n):^58}")
    print("=" * 58)
    print(f"  {'#':<4} {'Date':<20} {'Diff':<8} {'WPM':<8} {'Acc%'}")
    print("-" * 58)
    for rank, entry in enumerate(sorted_history[:top_n], start=1):
        print(
            f"  {rank:<4} {entry.get('timestamp', 'N/A'):<20} "
            f"{entry.get('difficulty', '?'):<8} "
            f"{entry.get('wpm', 0):<8} "
            f"{entry.get('accuracy', 0)}%"
        )
    print("=" * 58 + "\n")


# ---------------------------------------------------------------------------
# DISPLAY HELPERS
# ---------------------------------------------------------------------------

def print_comparison(comparison: list[tuple[str, bool]]) -> None:
    """
    Print a character-level diff in the terminal.
    Correct chars are shown normally; wrong chars are surrounded by [ ].

    Args:
        comparison: Output of compare_text().
    """
    line = ""
    for char, correct in comparison:
        if correct:
            line += char
        else:
            display = char if char != " " else "_"
            line += f"[{display}]"
    print(f"\n  Diff  : {line}\n")


def print_result(wpm: float, accuracy: float, elapsed: float,
                 analysis: dict) -> None:
    """
    Pretty-print the test results.

    Args:
        wpm:      Words per minute.
        accuracy: Accuracy percentage.
        elapsed:  Elapsed time in seconds.
        analysis: Output of analyse_mistakes().
    """
    print("\n" + "=" * 50)
    print("           📊  YOUR RESULTS")
    print("=" * 50)
    print(f"  ⏱  Time Taken  : {elapsed:.2f} seconds")
    print(f"  🚀  WPM         : {wpm}")
    print(f"  🎯  Accuracy    : {accuracy}%")
    wrong = analysis["wrong_pairs"]
    print(f"  ❌  Mistyped    : {len(wrong)} character(s)")
    if wrong:
        pairs_str = ", ".join(f"'{e}'→'{g}'" for e, g in wrong[:8])
        if len(wrong) > 8:
            pairs_str += " …"
        print(f"  🔍  Details    : {pairs_str}")
    print("\n  💡  Suggestions:")
    for s in analysis["suggestions"]:
        print(f"  {s}")
    print("=" * 50 + "\n")


# ---------------------------------------------------------------------------
# MAIN APPLICATION LOOP
# ---------------------------------------------------------------------------

def run_cli() -> None:
    """Entry-point for the CLI typing speed tester."""
    print("\n" + "=" * 50)
    print("      ⌨️   TYPING SPEED TESTER  (CLI)")
    print("=" * 50)

    while True:
        print("\nMenu:")
        print("  [1] Start Test")
        print("  [2] View Leaderboard")
        print("  [3] Quit")
        choice = input("\n  Choose an option: ").strip()

        if choice == "3":
            print("\n  Goodbye! Keep practising! 👋\n")
            break

        elif choice == "2":
            show_leaderboard()

        elif choice == "1":
            # --- Choose difficulty ---
            print("\n  Difficulty: [1] Easy  [2] Medium  [3] Hard")
            diff_map = {"1": "easy", "2": "medium", "3": "hard"}
            diff_choice = input("  Choose difficulty (default=2): ").strip()
            difficulty = diff_map.get(diff_choice, "medium")

            sentence = generate_sentence(difficulty)

            print("\n" + "-" * 50)
            print("  Type the sentence below exactly.")
            print("  Press ENTER when done.\n")
            print(f"  >>> {sentence}")
            print("-" * 50)

            # --- Wait for first keystroke then start timer ---
            input("  Press ENTER to start, then type above and press ENTER: ")
            # Re-display sentence so user can see it while typing
            print(f"\n  >>> {sentence}\n")
            start_time = time.time()
            typed = input("  Your input: ")
            elapsed = time.time() - start_time

            # --- Edge cases ---
            if not typed.strip():
                print("\n  ⚠️  Empty input detected. Test cancelled.\n")
                continue
            if elapsed < 0.5:
                print("\n  ⚠️  Too fast! Please type the sentence yourself.\n")
                continue

            # --- Calculate ---
            wpm = calculate_wpm(typed, elapsed)
            accuracy = calculate_accuracy(sentence, typed)
            comparison = compare_text(sentence, typed)
            analysis = analyse_mistakes(sentence, typed)

            # --- Display ---
            print_comparison(comparison)
            print_result(wpm, accuracy, elapsed, analysis)

            # --- Save history ---
            record = {
                "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M"),
                "difficulty": difficulty,
                "wpm": wpm,
                "accuracy": accuracy,
                "elapsed_seconds": round(elapsed, 2),
                "sentence": sentence,
            }
            save_history(record)
            print("  ✅  Result saved to history.\n")

        else:
            print("\n  ⚠️  Invalid option. Please choose 1, 2, or 3.\n")


if __name__ == "__main__":
    run_cli()
