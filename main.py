"""
main.py — Squares word game bot.

Usage:
    python main.py [--rows R] [--cols C] [--recalibrate] [--dry-run] [--manual]
"""

import argparse
import sys
import time

import config
from calibration import Calibrator
from letter_detection import read_grid, show_detected_grid
from word_solver import solve
from mouse_controller import drag_word
from dictionary import build_trie


def parse_args():
    p = argparse.ArgumentParser(description="Squares Word Game Bot")
    p.add_argument("--rows",        type=int, default=config.GRID_ROWS)
    p.add_argument("--cols",        type=int, default=config.GRID_COLS)
    p.add_argument("--recalibrate", action="store_true")
    p.add_argument("--dry-run",     action="store_true")
    p.add_argument("--manual",      action="store_true")
    p.add_argument("--min-len",     type=int, default=config.MIN_WORD_LENGTH)
    p.add_argument("--save-crops",  action="store_true",
                   help="Save cell crop images to debug_crops/ for OCR debugging")
    return p.parse_args()


def read_current_grid(args, cal):
    if args.manual:
        from letter_detection import _manual_input
        return _manual_input([[None]*args.cols for _ in range(args.rows)], args.rows, args.cols)
    return read_grid(cal.cell_centers, cal.cell_size, args.rows, args.cols,
                     save_debug=args.save_crops)


def main():
    args = parse_args()
    rows, cols = args.rows, args.cols

    print(f"\n=== Squares Word Bot ===")
    print(f"Grid: {rows}x{cols}")

    # Build dictionary once
    print("[Dictionary] Loading...")
    trie = build_trie(min_len=args.min_len)

    # Calibrate once
    cal = Calibrator(rows, cols)
    if args.recalibrate:
        import os
        if os.path.exists(config.CALIBRATION_FILE):
            os.remove(config.CALIBRATION_FILE)
    if not cal.load_or_run():
        print("[Error] Calibration cancelled.")
        sys.exit(1)

    if args.dry_run:
        grid = read_current_grid(args, cal)
        show_detected_grid(grid, cal.cell_centers, cal.cell_size)
        all_letters = [cell for row in grid for cell in row]
        unknown = all_letters.count('?')
        if unknown > 0:
            print(f"[Debug] Grid has {unknown}/{len(all_letters)} unknown ('?') cells — OCR may be failing")
        words = solve(grid, trie, min_len=args.min_len)
        print(f"Found {len(words)} words:")
        for word, path in words:
            print(f"  {word}")
        return

    print("\n[Bot] Starting in 3 seconds — switch to game window!")
    time.sleep(3)

    total_played = 0
    consecutive_empty = 0

    while True:
        # Read current grid state
        grid = read_current_grid(args, cal)
        show_detected_grid(grid, cal.cell_centers, cal.cell_size)

        # Sanity-check OCR output
        all_letters = [cell for row in grid for cell in row]
        unknown = all_letters.count('?')
        if unknown > 0:
            print(f"[Debug] Grid has {unknown}/{len(all_letters)} unknown ('?') cells — OCR may be failing")

        # Solve
        words = solve(grid, trie, min_len=args.min_len)

        if not words:
            consecutive_empty += 1
            if consecutive_empty >= 3:
                print("[Bot] No words found 3 times in a row — stopping.")
                break
            print("[Bot] No words found, waiting for grid update...")
            time.sleep(1)
            continue

        consecutive_empty = 0

        # Play the best word (longest first)
        word, path = words[0]
        print(f"[{total_played+1}] Playing: {word}")
        drag_word(path, cal.cell_centers)
        total_played += 1

        # Wait for grid animation to settle before re-reading
        time.sleep(config.GRID_SETTLE_DELAY)

    print(f"\n[Bot] Done! Played {total_played} words.")


if __name__ == "__main__":
    main()
