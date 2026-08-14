from __future__ import annotations

from pathlib import Path
from PIL import ImageGrab

from .window import WindowInfo, client_bounds


def capture_window(window: WindowInfo, destination: Path) -> Path:
    destination.parent.mkdir(parents=True, exist_ok=True)
    bounds = client_bounds(window.hwnd)
    image = ImageGrab.grab(bbox=bounds.as_bbox(), all_screens=True)
    image.save(destination, format="PNG", optimize=True)
    return destination
