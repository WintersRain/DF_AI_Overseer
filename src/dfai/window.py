from __future__ import annotations

from dataclasses import dataclass
import ctypes
from ctypes import wintypes
import os
from pathlib import Path
import re
import sys


if sys.platform != "win32":
    raise RuntimeError("DF AI Overseer currently requires Windows")

user32 = ctypes.windll.user32
kernel32 = ctypes.windll.kernel32
PROCESS_QUERY_LIMITED_INFORMATION = 0x1000

user32.GetWindowThreadProcessId.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.DWORD)]
user32.GetWindowThreadProcessId.restype = wintypes.DWORD
kernel32.OpenProcess.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
kernel32.OpenProcess.restype = wintypes.HANDLE
kernel32.QueryFullProcessImageNameW.argtypes = [
    wintypes.HANDLE,
    wintypes.DWORD,
    wintypes.LPWSTR,
    ctypes.POINTER(wintypes.DWORD),
]
kernel32.QueryFullProcessImageNameW.restype = wintypes.BOOL
kernel32.CloseHandle.argtypes = [wintypes.HANDLE]
kernel32.CloseHandle.restype = wintypes.BOOL

@dataclass(frozen=True)
class WindowInfo:
    hwnd: int
    title: str
    process_path: str = ""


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


def process_path_for_window(hwnd: int) -> str:
    process_id = wintypes.DWORD()
    user32.GetWindowThreadProcessId(hwnd, ctypes.byref(process_id))
    if not process_id.value:
        return ""
    process = kernel32.OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION, False, process_id.value)
    if not process:
        return ""
    try:
        capacity = wintypes.DWORD(32768)
        buffer = ctypes.create_unicode_buffer(capacity.value)
        if not kernel32.QueryFullProcessImageNameW(process, 0, buffer, ctypes.byref(capacity)):
            return ""
        return buffer.value
    finally:
        kernel32.CloseHandle(process)


def _normalized_path(path: str) -> str:
    return os.path.normcase(os.path.abspath(path)) if path else ""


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
            windows.append(WindowInfo(int(hwnd), title, process_path_for_window(int(hwnd))))
        return True

    user32.EnumWindows(callback, 0)
    return windows


def find_unique_window(title_pattern: str, executable: str = "") -> WindowInfo:
    regex = re.compile(title_pattern, re.IGNORECASE)
    matches = [window for window in visible_windows() if regex.search(window.title)]
    if executable:
        expected = _normalized_path(str(Path(executable)))
        matches = [window for window in matches if _normalized_path(window.process_path) == expected]
    if not matches:
        suffix = f" from {executable!r}" if executable else ""
        raise RuntimeError(f"No visible window matches {title_pattern!r}{suffix}")
    if len(matches) > 1:
        titles = ", ".join(repr(item.title) for item in matches)
        raise RuntimeError(f"Multiple windows match {title_pattern!r}: {titles}")
    return matches[0]


def window_still_belongs_to_process(window: WindowInfo) -> bool:
    return bool(window.process_path) and (
        _normalized_path(process_path_for_window(window.hwnd)) == _normalized_path(window.process_path)
    )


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
