"""
calibration.py — 2-click calibration: click center of top-left cell and
center of bottom-right cell. Derives all cell centers from these two points.
"""

import json
import os
import numpy as np
import cv2
import sys

sys.path.insert(0, os.path.dirname(__file__))
import config


class Calibrator:
    def __init__(self, rows: int, cols: int):
        self.rows = rows
        self.cols = cols
        self.cell_centers = None   # shape (rows, cols, 2) — screen (x, y)
        self.cell_size = None      # average cell size in pixels
        self._clicks = []

    def load_or_run(self) -> bool:
        if self._load():
            print("[Calibration] Loaded from", config.CALIBRATION_FILE)
            return True
        print("[Calibration] Starting interactive setup...")
        return self.run()

    def run(self) -> bool:
        import pyautogui

        print("\n[Calibration] Hover-and-press mode.")
        print("  1. Switch to the game window.")
        print("  2. Hover your mouse over the CENTER of the TOP-LEFT tile, then come back")
        print("     here and press Enter.")
        print("  3. Do the same for the BOTTOM-RIGHT tile.")
        print("  (Type 'q' and Enter at any prompt to cancel.)\n")

        coords = []
        labels = ["TOP-LEFT", "BOTTOM-RIGHT"]
        for label in labels:
            input(f"  Hover over the {label} tile center, then press Enter... ")
            x, y = pyautogui.position()
            print(f"  Recorded {label}: ({x}, {y})")
            coords.append((x, y))

        tl, br = coords[0], coords[1]
        self._compute(tl, br)
        self._save()
        print("[Calibration] Complete.")
        return True

    def _compute(self, tl, br):
        rows, cols = self.rows, self.cols
        # Cell spacing
        cell_w = (br[0] - tl[0]) / (cols - 1)
        cell_h = (br[1] - tl[1]) / (rows - 1)
        self.cell_size = (cell_w + cell_h) / 2

        centers = np.zeros((rows, cols, 2), dtype=np.float32)
        for r in range(rows):
            for c in range(cols):
                centers[r][c][0] = tl[0] + c * cell_w
                centers[r][c][1] = tl[1] + r * cell_h
        self.cell_centers = centers

    def _save(self):
        data = {
            "grid_rows": self.rows,
            "grid_cols": self.cols,
            "cell_centers": self.cell_centers.tolist(),
            "cell_size": float(self.cell_size),
        }
        with open(config.CALIBRATION_FILE, "w") as f:
            json.dump(data, f, indent=2)

    def _load(self) -> bool:
        if not os.path.exists(config.CALIBRATION_FILE):
            return False
        try:
            with open(config.CALIBRATION_FILE) as f:
                data = json.load(f)
            if data["grid_rows"] != self.rows or data["grid_cols"] != self.cols:
                print("[Calibration] Grid size mismatch — re-calibrating.")
                return False
            self.cell_centers = np.array(data["cell_centers"], dtype=np.float32)
            self.cell_size = data["cell_size"]
            return True
        except Exception as e:
            print(f"[Calibration] Load failed: {e}")
            return False
