"""
mouse_controller.py — Drag across letter tiles to spell a word.
"""

import time
import pyautogui
import config


def drag_word(path: list[tuple], cell_centers):
    """
    Drag the mouse through all cells in path to spell a word.
    path: list of (row, col) tuples in order.
    """
    if not path:
        return

    # Start position
    r0, c0 = path[0]
    x0 = int(cell_centers[r0][c0][0])
    y0 = int(cell_centers[r0][c0][1])

    pyautogui.moveTo(x0, y0, duration=0.05)
    pyautogui.mouseDown(button='left')
    time.sleep(0.03)

    for r, c in path[1:]:
        x = int(cell_centers[r][c][0])
        y = int(cell_centers[r][c][1])
        pyautogui.moveTo(x, y, duration=config.DRAG_STEP_DURATION)
        time.sleep(0.02)

    pyautogui.mouseUp(button='left')
    time.sleep(config.WORD_DELAY)
