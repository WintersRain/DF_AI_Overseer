from __future__ import annotations

import ctypes
from ctypes import wintypes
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

INPUT_MOUSE = 0
INPUT_KEYBOARD = 1
KEYEVENTF_EXTENDEDKEY = 0x0001
KEYEVENTF_KEYUP = 0x0002
KEYEVENTF_SCANCODE = 0x0008
MOUSEEVENTF_MOVE = 0x0001
MOUSEEVENTF_LEFTDOWN = 0x0002
MOUSEEVENTF_LEFTUP = 0x0004
MOUSEEVENTF_RIGHTDOWN = 0x0008
MOUSEEVENTF_RIGHTUP = 0x0010
MOUSEEVENTF_VIRTUALDESK = 0x4000
MOUSEEVENTF_ABSOLUTE = 0x8000
SM_XVIRTUALSCREEN = 76
SM_YVIRTUALSCREEN = 77
SM_CXVIRTUALSCREEN = 78
SM_CYVIRTUALSCREEN = 79
ULONG_PTR = wintypes.WPARAM


class MouseInput(ctypes.Structure):
    _fields_ = [
        ("dx", wintypes.LONG),
        ("dy", wintypes.LONG),
        ("mouse_data", wintypes.DWORD),
        ("flags", wintypes.DWORD),
        ("time", wintypes.DWORD),
        ("extra_info", ULONG_PTR),
    ]


class KeyboardInput(ctypes.Structure):
    _fields_ = [
        ("virtual_key", wintypes.WORD),
        ("scan_code", wintypes.WORD),
        ("flags", wintypes.DWORD),
        ("time", wintypes.DWORD),
        ("extra_info", ULONG_PTR),
    ]


class InputPayload(ctypes.Union):
    _fields_ = [("mouse", MouseInput), ("keyboard", KeyboardInput)]


class Input(ctypes.Structure):
    _anonymous_ = ("payload",)
    _fields_ = [("kind", wintypes.DWORD), ("payload", InputPayload)]


user32.SendInput.argtypes = [wintypes.UINT, ctypes.POINTER(Input), ctypes.c_int]
user32.SendInput.restype = wintypes.UINT
user32.GetSystemMetrics.argtypes = [ctypes.c_int]
user32.GetSystemMetrics.restype = ctypes.c_int
user32.MapVirtualKeyW.argtypes = [wintypes.UINT, wintypes.UINT]
user32.MapVirtualKeyW.restype = wintypes.UINT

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

    @staticmethod
    def _send_input(payload: Input) -> None:
        sent = user32.SendInput(1, ctypes.byref(payload), ctypes.sizeof(Input))
        if sent != 1:
            raise ctypes.WinError()

    @classmethod
    def _send_mouse(cls, flags: int, dx: int = 0, dy: int = 0) -> None:
        payload = Input()
        payload.kind = INPUT_MOUSE
        payload.mouse = MouseInput(dx, dy, 0, flags, 0, 0)
        cls._send_input(payload)

    @classmethod
    def _send_keyboard(cls, virtual_key: int, flags: int = 0) -> None:
        scan_code = user32.MapVirtualKeyW(virtual_key, 0)
        if not scan_code:
            raise ValueError(f"Windows cannot map virtual key 0x{virtual_key:02X} to a scan code")
        extended_keys = {
            VK["pageup"], VK["pagedown"], VK["end"], VK["home"],
            VK["left"], VK["up"], VK["right"], VK["down"], VK["delete"],
        }
        scan_flags = flags | KEYEVENTF_SCANCODE
        if virtual_key in extended_keys:
            scan_flags |= KEYEVENTF_EXTENDEDKEY
        payload = Input()
        payload.kind = INPUT_KEYBOARD
        payload.keyboard = KeyboardInput(0, scan_code, scan_flags, 0, 0)
        cls._send_input(payload)

    def _click(self, x_norm: float, y_norm: float, button: str) -> None:
        bounds = client_bounds(self.window.hwnd)
        x = bounds.left + round(x_norm * max(bounds.width - 1, 1))
        y = bounds.top + round(y_norm * max(bounds.height - 1, 1))
        virtual_left = user32.GetSystemMetrics(SM_XVIRTUALSCREEN)
        virtual_top = user32.GetSystemMetrics(SM_YVIRTUALSCREEN)
        virtual_width = user32.GetSystemMetrics(SM_CXVIRTUALSCREEN)
        virtual_height = user32.GetSystemMetrics(SM_CYVIRTUALSCREEN)
        x_absolute = round((x - virtual_left) * 65535 / max(virtual_width - 1, 1))
        y_absolute = round((y - virtual_top) * 65535 / max(virtual_height - 1, 1))
        self._send_mouse(
            MOUSEEVENTF_MOVE | MOUSEEVENTF_ABSOLUTE | MOUSEEVENTF_VIRTUALDESK,
            x_absolute,
            y_absolute,
        )
        time.sleep(0.05)
        if button == "left":
            down, up = MOUSEEVENTF_LEFTDOWN, MOUSEEVENTF_LEFTUP
        else:
            down, up = MOUSEEVENTF_RIGHTDOWN, MOUSEEVENTF_RIGHTUP
        self._send_mouse(down)
        time.sleep(0.04)
        self._send_mouse(up)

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

    @classmethod
    def _down(cls, vk: int) -> None:
        cls._send_keyboard(vk)

    @classmethod
    def _up(cls, vk: int) -> None:
        cls._send_keyboard(vk, KEYEVENTF_KEYUP)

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
