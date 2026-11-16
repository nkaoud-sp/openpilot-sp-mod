#!/usr/bin/env python3
"""
Mouse automation loop v2 (Windows-ready).

The cursor stays at ONE fixed location the whole time. Instead of stepping
down by a measured row height, each iteration scrolls the mouse wheel exactly
one notch so the next row lands under the (unmoved) cursor.

Per iteration:
  1. Move to the fixed anchor location.
  2. OCR-read the text under the cursor (identity/repeat check — optional).
  3. Right-click to open the context menu.
  4. Press Down arrow twice, then Enter.
  5. Type ".zip".
  6. Press Enter.
  7. Scroll the wheel one notch (advances the list by one row).
  8. Repeat.

Dependencies:
    pip install pyautogui pillow pytesseract
    winget install UB-Mannheim.TesseractOCR      (OCR engine, repeat check only)

Run from a terminal. Fling the mouse into a screen corner to abort.
"""

import sys
import time

# --- Windows: make this process DPI-aware so coordinates match real pixels ---
if sys.platform == "win32":
    import ctypes
    try:
        ctypes.windll.shcore.SetProcessDpiAwareness(2)   # per-monitor DPI aware
    except Exception:
        try:
            ctypes.windll.user32.SetProcessDPIAware()
        except Exception:
            pass

import pyautogui

try:
    import pytesseract
    _OCR_AVAILABLE = True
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

# Scroll: on Windows one wheel notch = 120 units. Negative scrolls DOWN.
# If one notch moves more/less than one row for you, change the multiplier.
SCROLL_NOTCHES  = 1             # how many notches to scroll per iteration
SCROLL_UNITS    = -120 * SCROLL_NOTCHES   # negative = down; pyautogui "clicks"

# --- Waits (all in seconds) ---
START_DELAY     = 3             # before the anchor-capture step
RETURN_DELAY    = 3             # after capture, to return to the target window
MOVE_DURATION   = 1             # each mouse glide takes this long (0 = instant)
PAUSE           = 1             # pause after each pyautogui action
MENU_WAIT       = 1             # wait for the context menu to render
TYPE_INTERVAL   = 1             # delay between each typed character
SCROLL_WAIT     = 1             # wait after scrolling for the list to settle

USE_OCR         = True          # False = skip reading/repeat-guard entirely
OCR_BOX         = (260, 26)     # w,h of region OCR'd to read a row's text
ABORT_ON_REPEAT = True          # stop if a row repeats (scroll didn't advance)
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
    """OCR a small box centered on (x, y). Returns None if OCR is disabled
    or fails, so the caller skips the repeat guard instead of crashing."""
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


def capture_anchor():
    """Ask the user to hover the fixed target spot; return (x, y)."""
    print(f"\nCapturing anchor in {START_DELAY}s...")
    time.sleep(START_DELAY)
    input("  Hover the TARGET spot (the first item), then press Enter here... ")
    x, y = pyautogui.position()
    print(f"  Anchor = ({x},{y})")
    return x, y


def main():
    anchor_x, anchor_y = capture_anchor()

    print(f"\nReturn to the target window — starting in {RETURN_DELAY}s...")
    time.sleep(RETURN_DELAY)

    prev_text = None
    for i in range(N):
        # 1. Move to the fixed anchor (cursor never shifts between rows)
        pyautogui.moveTo(anchor_x, anchor_y, duration=MOVE_DURATION)

        # 2. Read + repeat check (ignores a '.zip' this script added).
        #    If the same text shows up again, the scroll didn't advance.
        text = read_text_at_cursor(anchor_x, anchor_y)
        print(f"[{i + 1}/{N}] ({anchor_x},{anchor_y}): {text!r}")
        if text is not None:
            norm = normalize(text)
            if prev_text is not None and norm and norm == prev_text:
                print("ABORT: row matches the previous item — scroll did not "
                      "advance; refusing to re-edit the same file.")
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

        # 7. Scroll one notch so the next row lands under the cursor.
        #    (Cursor is still at the anchor, which must be over the list.)
        pyautogui.moveTo(anchor_x, anchor_y)   # ensure wheel targets the list
        pyautogui.scroll(SCROLL_UNITS)
        time.sleep(SCROLL_WAIT)

    print("\nDone.")


if __name__ == "__main__":
    main()
