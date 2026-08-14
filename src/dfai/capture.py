from __future__ import annotations

from pathlib import Path
from PIL import ImageGrab

from .window import WindowInfo, client_bounds, foreground_hwnd, window_still_belongs_to_process


def capture_window(window: WindowInfo, destination: Path) -> Path:
    if not window_still_belongs_to_process(window):
        raise RuntimeError("Capture guard detected a changed game process")
    if foreground_hwnd() != window.hwnd:
        raise RuntimeError("Dwarf Fortress is not foreground; capture refused without changing focus")
    destination.parent.mkdir(parents=True, exist_ok=True)
    bounds = client_bounds(window.hwnd)
    image = ImageGrab.grab(bbox=bounds.as_bbox(), all_screens=True)
    image.save(destination, format="PNG", optimize=True)
    return destination
