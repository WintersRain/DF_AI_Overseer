from __future__ import annotations

from dataclasses import dataclass
import ctypes
from ctypes import wintypes
import re
import sys


if sys.platform != "win32":
    raise RuntimeError("DF AI Overseer currently requires Windows")

user32 = ctypes.windll.user32


@dataclass(frozen=True)
class WindowInfo:
    hwnd: int
    title: str


@dataclass(frozen=True)
class Bounds:
    left: int
    top: int
    right: int
    bottom: int

    @property
    def width(self) -> int:
        return self.right - self.left

    @property
    def height(self) -> int:
        return self.bottom - self.top

    def as_bbox(self) -> tuple[int, int, int, int]:
        return self.left, self.top, self.right, self.bottom


def visible_windows() -> list[WindowInfo]:
    windows: list[WindowInfo] = []
    callback_type = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)

    @callback_type
    def callback(hwnd: int, _lparam: int) -> bool:
        if not user32.IsWindowVisible(hwnd):
            return True
        length = user32.GetWindowTextLengthW(hwnd)
        if length <= 0:
            return True
        buffer = ctypes.create_unicode_buffer(length + 1)
        user32.GetWindowTextW(hwnd, buffer, length + 1)
        title = buffer.value.strip()
        if title:
            windows.append(WindowInfo(int(hwnd), title))
        return True

    user32.EnumWindows(callback, 0)
    return windows


def find_unique_window(title_pattern: str) -> WindowInfo:
    regex = re.compile(title_pattern, re.IGNORECASE)
    matches = [window for window in visible_windows() if regex.search(window.title)]
    if not matches:
        raise RuntimeError(f"No visible window matches {title_pattern!r}")
    if len(matches) > 1:
        titles = ", ".join(repr(item.title) for item in matches)
        raise RuntimeError(f"Multiple windows match {title_pattern!r}: {titles}")
    return matches[0]


def client_bounds(hwnd: int) -> Bounds:
    rect = wintypes.RECT()
    if not user32.GetClientRect(hwnd, ctypes.byref(rect)):
        raise ctypes.WinError()
    origin = wintypes.POINT(0, 0)
    if not user32.ClientToScreen(hwnd, ctypes.byref(origin)):
        raise ctypes.WinError()
    bounds = Bounds(
        left=origin.x,
        top=origin.y,
        right=origin.x + rect.right,
        bottom=origin.y + rect.bottom,
    )
    if bounds.width <= 0 or bounds.height <= 0:
        raise RuntimeError("Target window has an empty client area; restore it first")
    return bounds


def foreground_hwnd() -> int:
    return int(user32.GetForegroundWindow())


def focus_window(hwnd: int) -> None:
    user32.ShowWindow(hwnd, 9)  # SW_RESTORE
    if not user32.SetForegroundWindow(hwnd):
        raise RuntimeError("Windows refused to focus the target game window")
