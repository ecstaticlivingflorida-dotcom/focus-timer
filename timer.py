#!/usr/bin/env python3
"""Focus Timer — a terminal pomodoro timer with session tracking."""

import time
import sys
import os
import json
import signal
from datetime import datetime, date

LOG_FILE = os.path.join(os.path.dirname(__file__), "sessions.json")

COLORS = {
    "red": "\033[91m",
    "green": "\033[92m",
    "yellow": "\033[93m",
    "blue": "\033[94m",
    "cyan": "\033[96m",
    "bold": "\033[1m",
    "reset": "\033[0m",
}


def c(color, text):
    return f"{COLORS[color]}{text}{COLORS['reset']}"


def notify(title, message):
    """Send a system notification (macOS)."""
    os.system(
        f'osascript -e \'display notification "{message}" with title "{title}" sound name "Glass"\''
    )


def load_sessions():
    if not os.path.exists(LOG_FILE):
        return []
    with open(LOG_FILE) as f:
        return json.load(f)


def save_session(kind, minutes, label):
    sessions = load_sessions()
    sessions.append(
        {
            "date": date.today().isoformat(),
            "time": datetime.now().strftime("%H:%M"),
            "kind": kind,
            "minutes": minutes,
            "label": label,
        }
    )
    with open(LOG_FILE, "w") as f:
        json.dump(sessions, f, indent=2)


def show_log():
    sessions = load_sessions()
    if not sessions:
        print(c("yellow", "No sessions logged yet."))
        return

    today = date.today().isoformat()
    today_sessions = [s for s in sessions if s["date"] == today]
    focus_today = sum(s["minutes"] for s in today_sessions if s["kind"] == "focus")
    total_focus = sum(s["minutes"] for s in sessions if s["kind"] == "focus")

    print(c("bold", "\n── Session Log ──────────────────────"))
    for s in sessions[-10:]:
        icon = "🍅" if s["kind"] == "focus" else "☕"
        label = f"  {s['label']}" if s["label"] else ""
        print(f"  {s['date']} {s['time']}  {icon} {s['minutes']}m{label}")

    print(c("bold", "─────────────────────────────────────"))
    print(f"  Today: {c('green', str(focus_today) + ' min')} focused")
    print(f"  All time: {c('cyan', str(total_focus) + ' min')} focused\n")


def countdown(seconds, label, color):
    interrupted = False

    def handle_interrupt(sig, frame):
        nonlocal interrupted
        interrupted = True

    old_handler = signal.signal(signal.SIGINT, handle_interrupt)

    try:
        while seconds > 0 and not interrupted:
            mins, secs = divmod(seconds, 60)
            bar_total = 20
            elapsed_pct = 1 - (seconds / (seconds + 1))  # rough progress
            timer_str = f"  {c(color, f'{mins:02d}:{secs:02d}')}  {label}"
            sys.stdout.write(f"\r{timer_str}   ")
            sys.stdout.flush()
            time.sleep(1)
            seconds -= 1
    finally:
        signal.signal(signal.SIGINT, old_handler)

    print()
    return not interrupted


def run_session(kind, minutes, label=""):
    seconds = minutes * 60
    if kind == "focus":
        color = "red"
        icon = "🍅"
        done_msg = "Focus session complete!"
    else:
        color = "green"
        icon = "☕"
        done_msg = "Break over!"

    print(c("bold", f"\n{icon}  {kind.capitalize()} — {minutes} min") + (f"  [{label}]" if label else ""))
    print(c("yellow", "  Press Ctrl+C to stop early\n"))

    completed = countdown(seconds, kind, color)

    if completed:
        print(c("green", f"  ✓ {done_msg}"))
        notify("Focus Timer", done_msg)
        save_session(kind, minutes, label)
    else:
        elapsed = max(1, minutes - (seconds // 60))  # rough
        print(c("yellow", f"\n  Stopped early (~{elapsed} min logged)."))
        save_session(kind, elapsed, label + " (partial)")


def prompt_int(msg, default):
    raw = input(f"  {msg} [{default}]: ").strip()
    if not raw:
        return default
    try:
        return int(raw)
    except ValueError:
        return default


def main():
    print(c("bold", "\n🍅  Focus Timer\n"))

    if "--log" in sys.argv or "-l" in sys.argv:
        show_log()
        return

    print("  Commands: [f]ocus  [b]reak  [l]og  [q]uit\n")

    focus_min = 25
    break_min = 5
    session_label = ""

    while True:
        cmd = input(c("cyan", "  > ")).strip().lower()

        if cmd in ("q", "quit", "exit"):
            print("  Goodbye!\n")
            break

        elif cmd in ("l", "log"):
            show_log()

        elif cmd.startswith("set focus"):
            parts = cmd.split()
            if len(parts) == 3 and parts[2].isdigit():
                focus_min = int(parts[2])
                print(f"  Focus set to {focus_min} min")

        elif cmd.startswith("set break"):
            parts = cmd.split()
            if len(parts) == 3 and parts[2].isdigit():
                break_min = int(parts[2])
                print(f"  Break set to {break_min} min")

        elif cmd.startswith("label "):
            session_label = cmd[6:].strip()
            print(f"  Label set to '{session_label}'")

        elif cmd in ("f", "focus"):
            run_session("focus", focus_min, session_label)

        elif cmd in ("b", "break"):
            run_session("break", break_min, session_label)

        elif cmd in ("h", "help", "?"):
            print()
            print("  f / focus       — start a focus session")
            print("  b / break       — start a break")
            print("  l / log         — show recent sessions")
            print("  label <text>    — tag the next session")
            print("  set focus <n>   — set focus minutes (default 25)")
            print("  set break <n>   — set break minutes (default 5)")
            print("  q               — quit")
            print()

        else:
            print(c("yellow", "  Unknown command. Type 'h' for help."))


if __name__ == "__main__":
    main()
