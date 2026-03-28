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
        from PIL import Image

        print("\n[Calibration] A screenshot window will open.")
        print("  Click 1: center of the TOP-LEFT letter tile (the 'N' tile in your game)")
        print("  Click 2: center of the BOTTOM-RIGHT letter tile")
        print("  Press ESC to cancel.\n")

        # Take full screenshot
        pil_img = pyautogui.screenshot()
        screenshot = cv2.cvtColor(np.array(pil_img), cv2.COLOR_RGB2BGR)

        # Resize for display
        h, w = screenshot.shape[:2]
        scale = min(1.0, 1400 / w)
        disp_w, disp_h = int(w * scale), int(h * scale)
        display = cv2.resize(screenshot, (disp_w, disp_h))

        self._clicks = []
        self._display = display.copy()
        self._scale = scale

        win = "Calibration — click TOP-LEFT then BOTTOM-RIGHT tile center (ESC=cancel)"
        cv2.namedWindow(win, cv2.WINDOW_NORMAL)
        cv2.resizeWindow(win, disp_w, disp_h)
        cv2.setMouseCallback(win, self._on_click)

        prompts = [
            "Click CENTER of TOP-LEFT letter tile",
            "Click CENTER of BOTTOM-RIGHT letter tile",
        ]

        while len(self._clicks) < 2:
            img = self._display.copy()
            for pt in self._clicks:
                cv2.circle(img, pt, 10, (0, 255, 0), -1)
            idx = min(len(self._clicks), 1)
            cv2.putText(img, prompts[idx], (20, 50),
                        cv2.FONT_HERSHEY_SIMPLEX, 1.2, (0, 200, 255), 2)
            cv2.imshow(win, img)
            key = cv2.waitKey(50)
            if key == 27:
                cv2.destroyAllWindows()
                return False

        cv2.destroyAllWindows()

        # Convert display coords to screen coords
        s = self._scale
        tl = (int(self._clicks[0][0] / s), int(self._clicks[0][1] / s))
        br = (int(self._clicks[1][0] / s), int(self._clicks[1][1] / s))

        self._compute(tl, br)
        self._save()
        print("[Calibration] Complete.")
        return True

    def _on_click(self, event, x, y, flags, param):
        if event == cv2.EVENT_LBUTTONDOWN and len(self._clicks) < 2:
            self._clicks.append((x, y))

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
