import ctypes

from dfai.decision import Action
from dfai.input import Input, InputExecutor
from dfai.window import WindowInfo


def test_send_input_structure_has_windows_abi_size() -> None:
    expected = 40 if ctypes.sizeof(ctypes.c_void_p) == 8 else 28
    assert ctypes.sizeof(Input) == expected


def test_dry_run_never_reaches_windows_input(tmp_path) -> None:
    executor = InputExecutor(WindowInfo(0, "test"), tmp_path, live=False)
    action = Action("click", 0.5, 0.5, "left", None, (), None, None, "dry run")
    executor.execute(action)