"""
letter_detection.py — Read letters from the game grid via OCR or manual input.

Tries easyocr first, falls back to pytesseract, falls back to manual input.
"""

import numpy as np
import cv2
import pyautogui


def save_debug_crops(crops, rows, cols, folder="debug_crops"):
    """Save all cell crops to disk so you can inspect what OCR receives."""
    import os
    os.makedirs(folder, exist_ok=True)
    for r in range(rows):
        for c in range(cols):
            crop = crops[r][c]
            if crop is not None and crop.size > 0:
                gray = cv2.cvtColor(crop, cv2.COLOR_BGR2GRAY)
                enlarged = cv2.resize(gray, (96, 96), interpolation=cv2.INTER_CUBIC)
                _, thresh_inv = cv2.threshold(enlarged, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)
                _, thresh_norm = cv2.threshold(enlarged, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
                cv2.imwrite(f"{folder}/r{r}c{c}_raw.png", enlarged)
                cv2.imwrite(f"{folder}/r{r}c{c}_inv.png", thresh_inv)
                cv2.imwrite(f"{folder}/r{r}c{c}_norm.png", thresh_norm)
    print(f"[Debug] Saved cell crops to '{folder}/' — check these to verify OCR input")


def read_grid(cell_centers: np.ndarray, cell_size: float,
              rows: int, cols: int, save_debug: bool = False) -> list[list[str]]:
    """
    Screenshot the screen, crop each cell, OCR the letter.
    Returns 2D list of uppercase letters.
    """
    # Screenshot full screen
    pil_img = pyautogui.screenshot()
    screenshot = cv2.cvtColor(np.array(pil_img), cv2.COLOR_RGB2BGR)

    grid = []
    crops = []

    half = int(cell_size * 0.38)  # crop radius around cell center

    for r in range(rows):
        row_crops = []
        for c in range(cols):
            cx = int(cell_centers[r][c][0])
            cy = int(cell_centers[r][c][1])
            x1 = max(0, cx - half)
            y1 = max(0, cy - half)
            x2 = min(screenshot.shape[1], cx + half)
            y2 = min(screenshot.shape[0], cy + half)
            crop = screenshot[y1:y2, x1:x2]
            row_crops.append(crop)
        crops.append(row_crops)

    if save_debug:
        save_debug_crops(crops, rows, cols)

    # Try OCR methods
    letters = _ocr_easyocr(crops, rows, cols)
    if letters is None:
        letters = _ocr_pytesseract(crops, rows, cols)
    if letters is None:
        letters = _manual_input(crops, rows, cols)

    return letters


# ------------------------------------------------------------------
# OCR backends
# ------------------------------------------------------------------

def _ocr_easyocr(crops, rows, cols):
    try:
        import easyocr
        reader = easyocr.Reader(['en'], verbose=False)
        grid = []
        for r in range(rows):
            row = []
            for c in range(cols):
                crop = crops[r][c]
                letter = _easyocr_single(reader, crop)
                row.append(letter)
            grid.append(row)
        return grid
    except ImportError:
        return None
    except Exception as e:
        print(f"[OCR] easyocr failed: {e}")
        return None


def _easyocr_single(reader, crop):
    if crop.size == 0:
        return '?'
    gray = cv2.cvtColor(crop, cv2.COLOR_BGR2GRAY)
    enlarged = cv2.resize(gray, (96, 96), interpolation=cv2.INTER_CUBIC)
    # Try normal (dark letters on light bg) then inverted
    for flag in (cv2.THRESH_BINARY + cv2.THRESH_OTSU,
                 cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU):
        _, thresh = cv2.threshold(enlarged, 0, 255, flag)
        result = reader.readtext(thresh, detail=1, allowlist='ABCDEFGHIJKLMNOPQRSTUVWXYZ')
        if result:
            text = result[0][1].strip().upper()
            if text:
                return text[0]
    return '?'


def _ocr_pytesseract(crops, rows, cols):
    try:
        import pytesseract
        grid = []
        for r in range(rows):
            row = []
            for c in range(cols):
                crop = crops[r][c]
                letter = _tesseract_single(pytesseract, crop)
                row.append(letter)
            grid.append(row)
        return grid
    except ImportError:
        return None
    except Exception as e:
        print(f"[OCR] pytesseract failed: {e}")
        return None


def _tesseract_single(pytesseract, crop):
    if crop.size == 0:
        return '?'
    gray = cv2.cvtColor(crop, cv2.COLOR_BGR2GRAY)
    enlarged = cv2.resize(gray, (96, 96), interpolation=cv2.INTER_CUBIC)
    config_str = '--psm 10 -c tessedit_char_whitelist=ABCDEFGHIJKLMNOPQRSTUVWXYZ'
    for flag in (cv2.THRESH_BINARY + cv2.THRESH_OTSU,
                 cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU):
        _, thresh = cv2.threshold(enlarged, 0, 255, flag)
        text = pytesseract.image_to_string(thresh, config=config_str).strip().upper()
        if text:
            return text[0]
    return '?'


def _manual_input(crops, rows, cols):
    """Show grid crops and ask user to type the letters."""
    print("\n[OCR] Automatic letter detection unavailable.")
    print("A preview window will show the grid cells.")

    # Build a preview image showing all cells
    cell_size = 96
    margin = 4
    preview_w = cols * (cell_size + margin) + margin
    preview_h = rows * (cell_size + margin) + margin
    preview = np.ones((preview_h, preview_w, 3), dtype=np.uint8) * 200

    has_crops = any(crops[r][c] is not None for r in range(rows) for c in range(cols))
    if has_crops:
        for r in range(rows):
            for c in range(cols):
                crop = crops[r][c]
                if crop is not None and crop.size > 0:
                    resized = cv2.resize(crop, (cell_size, cell_size))
                    x = margin + c * (cell_size + margin)
                    y = margin + r * (cell_size + margin)
                    preview[y:y+cell_size, x:x+cell_size] = resized
        cv2.imshow("Grid Preview — type letters below", preview)
        cv2.waitKey(1000)

    print(f"\nType all {rows*cols} letters in reading order (left-to-right, top-to-bottom).")
    print(f"Example for a 4x4 grid: NALAЛTTBINTOGOUО")
    print("(no spaces, just the letters)")

    while True:
        raw = input("Letters: ").strip().upper()
        letters_only = ''.join(c for c in raw if c.isalpha())
        if len(letters_only) == rows * cols:
            break
        print(f"Need exactly {rows*cols} letters, got {len(letters_only)}. Try again.")

    cv2.destroyAllWindows()

    grid = []
    idx = 0
    for r in range(rows):
        row = []
        for c in range(cols):
            row.append(letters_only[idx])
            idx += 1
        grid.append(row)
    return grid


def show_detected_grid(grid: list[list[str]], cell_centers: np.ndarray,
                       cell_size: float):
    """Print the detected grid to console for verification."""
    print("\n[Grid detected]")
    for r, row in enumerate(grid):
        print("  " + "  ".join(row))
    print()
