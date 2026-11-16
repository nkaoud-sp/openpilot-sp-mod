#!/usr/bin/env python3
"""
Mouse automation loop (Windows-ready).

For each of N iterations:
  1. Move to the target row (anchored to the mouse position you measure).
  2. OCR-read the text under the cursor (identity check against the last item).
  3. Right-click to open the context menu.
  4. Press Down arrow twice, then Enter (selects the menu item).
  5. Type ".zip".
  6. Press Enter.
  7. Step down one row and repeat.

Dependencies:
    pip install pyautogui pillow pytesseract
    winget install UB-Mannheim.TesseractOCR      (the OCR engine, for the
                                                  identity/repeat check only)

Run it from a terminal. Fling the mouse into a screen corner to abort.
"""

import sys
import time

# --- Windows: make this process DPI-aware so coordinates match real pixels ---
# Must happen before pyautogui is imported / any screen call is made.
if sys.platform == "win32":
    import ctypes
    try:
        ctypes.windll.shcore.SetProcessDpiAwareness(2)   # per-monitor DPI aware
    except Exception:
        try:
            ctypes.windll.user32.SetProcessDPIAware()     # older Windows fallback
        except Exception:
            pass

import pyautogui

try:
    import pytesseract
    _OCR_AVAILABLE = True
    # If Tesseract isn't on PATH, point at the default install location.
    if sys.platform == "win32":
        pytesseract.pytesseract.tesseract_cmd = (
            r"C:\Program Files\Tesseract-OCR\tesseract.exe"
        )
except ImportError:
    _OCR_AVAILABLE = False


# ----------------------------------------------------------------------
# CONFIG
# ----------------------------------------------------------------------
N               = 5             # number of items to process
FILENAME_TEXT   = ".zip"        # text to type after the menu selection
MENU_DOWN_COUNT = 2             # Down-arrow presses in the menu before Enter

# --- Waits (all in seconds; default 1) ---
START_DELAY     = 3             # before the measuring step begins
RETURN_DELAY    = 3             # after measuring, to return to the target window
MOVE_DURATION   = 1             # each mouse glide takes this long (0 = instant)
PAUSE           = 1             # pause after each pyautogui action
MENU_WAIT       = 1             # wait for the context menu to render
TYPE_INTERVAL   = 1             # delay between each typed character of the text

USE_OCR         = True          # False = skip reading/repeat-guard entirely
OCR_BOX         = (260, 26)     # w,h of region OCR'd to read a row's text
ABORT_ON_REPEAT = True          # stop if a row repeats (re-editing same file)
# ----------------------------------------------------------------------

pyautogui.FAILSAFE = True
pyautogui.PAUSE = PAUSE


def normalize(text):
    """Lowercase, trim, drop a trailing '.zip' so an already-renamed item
    still compares equal to its original name."""
    t = text.strip().lower()
    while t.endswith(".zip"):
        t = t[: -len(".zip")].strip()
    return t


def read_text_at_cursor(x, y):
    """OCR a small box centered on (x, y) to read the hovered row's text.
    Returns None if OCR is disabled or fails — the caller then skips the
    repeat guard instead of crashing or aborting."""
    if not USE_OCR or not _OCR_AVAILABLE:
        return None
    try:
        w, h = OCR_BOX
        left, top = max(x - w // 2, 0), max(y - h // 2, 0)
        shot = pyautogui.screenshot(region=(left, top, w, h))
        return pytesseract.image_to_string(shot).strip()
    except Exception as e:
        print(f"    (OCR error, skipping repeat check: {e})")
        return None


def measure_row_pitch():
    """Ask the user to hover two consecutive rows; return (x, y, pitch)."""
    print(f"\nMeasuring in {START_DELAY}s...")
    time.sleep(START_DELAY)
    input("  Hover ROW 1 (the first item), then press Enter here... ")
    x1, y1 = pyautogui.position()
    input("  Now hover ROW 2 (the next item), then press Enter here... ")
    x2, y2 = pyautogui.position()
    pitch = y2 - y1
    if pitch <= 0:
        print(f"  WARNING: measured pitch is {pitch}px (rows should go "
              f"downward). Check your two hovers.")
    print(f"  Anchor = ({x1},{y1}),  row pitch = {pitch}px")
    return x1, y1, pitch


def main():
    start_x, start_y, row_height = measure_row_pitch()

    print(f"\nReturn to the target window — starting in {RETURN_DELAY}s...")
    time.sleep(RETURN_DELAY)

    prev_text = None
    for i in range(N):
        x = start_x
        y = start_y + i * row_height

        # 1. Move to the row
        pyautogui.moveTo(x, y, duration=MOVE_DURATION)

        # 2. Read + identity check (ignores a '.zip' this script added).
        #    If OCR is off/unavailable, text is None and the guard is skipped.
        text = read_text_at_cursor(x, y)
        print(f"[{i + 1}/{N}] ({x},{y}): {text!r}")
        if text is not None:
            norm = normalize(text)
            if prev_text is not None and norm and norm == prev_text:
                print("ABORT: row matches the previous item — refusing to "
                      "re-edit the same file.")
                if ABORT_ON_REPEAT:
                    return
            prev_text = norm

        # 3. Right-click to open the context menu
        pyautogui.rightClick()
        time.sleep(MENU_WAIT)

        # 4. Down arrow x MENU_DOWN_COUNT, then Enter
        for _ in range(MENU_DOWN_COUNT):
            pyautogui.press("down")
        pyautogui.press("enter")

        # 5. Type the text
        pyautogui.write(FILENAME_TEXT, interval=TYPE_INTERVAL)

        # 6. Confirm
        pyautogui.press("enter")

        time.sleep(PAUSE)

    print("\nDone.")


if __name__ == "__main__":
    main()
