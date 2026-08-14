from __future__ import annotations

import ctypes
import time
from pathlib import Path

from .decision import Action
from .window import (
    WindowInfo,
    client_bounds,
    foreground_hwnd,
    window_still_belongs_to_process,
)


user32 = ctypes.windll.user32
KEYEVENTF_KEYUP = 0x0002
MOUSEEVENTF_LEFTDOWN = 0x0002
MOUSEEVENTF_LEFTUP = 0x0004
MOUSEEVENTF_RIGHTDOWN = 0x0008
MOUSEEVENTF_RIGHTUP = 0x0010

VK = {
    "backspace": 0x08, "tab": 0x09, "enter": 0x0D, "escape": 0x1B,
    "space": 0x20, "pageup": 0x21, "pagedown": 0x22, "end": 0x23,
    "home": 0x24, "left": 0x25, "up": 0x26, "right": 0x27,
    "down": 0x28, "delete": 0x2E, "shift": 0x10, "ctrl": 0x11, "alt": 0x12,
    **{f"f{index}": 0x6F + index for index in range(1, 13)},
}


class InputExecutor:
    def __init__(self, window: WindowInfo, run_dir: Path, live: bool) -> None:
        self.window = window
        self.run_dir = run_dir
        self.live = live

    def execute(self, action: Action) -> None:
        self._check_stop()
        if not self.live:
            return
        self._guard_target()

        if action.kind == "click":
            self._click(action.x or 0, action.y or 0, action.button or "left")
        elif action.kind == "key":
            self._press(action.key or "")
        elif action.kind == "hotkey":
            self._hotkey(action.keys)
        elif action.kind == "type_text":
            self._type_text(action.text or "")
        elif action.kind == "wait":
            time.sleep(action.seconds or 0)
        elif action.kind in {"none", "stop"}:
            return

    def _check_stop(self) -> None:
        if (self.run_dir / "STOP").exists():
            raise KeyboardInterrupt("STOP file detected")

    def _guard_target(self) -> None:
        if not window_still_belongs_to_process(self.window):
            raise RuntimeError("Executable-identity guard refused to send input")
        if foreground_hwnd() != self.window.hwnd:
            raise RuntimeError("Foreground-window guard refused input without changing focus")

    def _click(self, x_norm: float, y_norm: float, button: str) -> None:
        bounds = client_bounds(self.window.hwnd)
        x = bounds.left + round(x_norm * max(bounds.width - 1, 1))
        y = bounds.top + round(y_norm * max(bounds.height - 1, 1))
        if not user32.SetCursorPos(x, y):
            raise ctypes.WinError()
        time.sleep(0.05)
        if button == "left":
            user32.mouse_event(MOUSEEVENTF_LEFTDOWN, 0, 0, 0, 0)
            user32.mouse_event(MOUSEEVENTF_LEFTUP, 0, 0, 0, 0)
        else:
            user32.mouse_event(MOUSEEVENTF_RIGHTDOWN, 0, 0, 0, 0)
            user32.mouse_event(MOUSEEVENTF_RIGHTUP, 0, 0, 0, 0)

    def _virtual_key(self, key: str) -> tuple[int, tuple[int, ...]]:
        lowered = key.lower()
        if lowered in VK:
            return VK[lowered], ()
        scan = user32.VkKeyScanW(ord(key))
        if scan == -1:
            raise ValueError(f"Windows cannot map key {key!r}")
        modifiers: list[int] = []
        state = (scan >> 8) & 0xFF
        if state & 1:
            modifiers.append(VK["shift"])
        if state & 2:
            modifiers.append(VK["ctrl"])
        if state & 4:
            modifiers.append(VK["alt"])
        return scan & 0xFF, tuple(modifiers)

    @staticmethod
    def _down(vk: int) -> None:
        user32.keybd_event(vk, 0, 0, 0)

    @staticmethod
    def _up(vk: int) -> None:
        user32.keybd_event(vk, 0, KEYEVENTF_KEYUP, 0)

    def _press(self, key: str) -> None:
        vk, modifiers = self._virtual_key(key)
        for modifier in modifiers:
            self._down(modifier)
        self._down(vk)
        time.sleep(0.03)
        self._up(vk)
        for modifier in reversed(modifiers):
            self._up(modifier)

    def _hotkey(self, keys: tuple[str, ...]) -> None:
        virtual_keys = [self._virtual_key(key)[0] for key in keys]
        for vk in virtual_keys:
            self._down(vk)
        time.sleep(0.05)
        for vk in reversed(virtual_keys):
            self._up(vk)

    def _type_text(self, text: str) -> None:
        for character in text:
            self._press(character)
            time.sleep(0.02)
