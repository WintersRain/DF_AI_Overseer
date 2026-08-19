from __future__ import annotations

import argparse
from pathlib import Path
import shutil
import subprocess
import sys

from .capture import capture_window
from .codex_runner import CodexRunner
from .config import discover_coppermind_source, discover_game_executable, executable_status, load_config
from .supervisor import Supervisor
from .window import find_unique_window, visible_windows


def project_root() -> Path:
    return Path(__file__).resolve().parents[2]


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Auditable autonomous Dwarf Fortress controller")
    parser.add_argument("--config", type=Path, default=None)
    subparsers = parser.add_subparsers(dest="command", required=True)
    subparsers.add_parser("doctor", help="Check runtime prerequisites")
    subparsers.add_parser("windows", help="List visible windows")
    subparsers.add_parser("capture", help="Capture the configured game window")
    subparsers.add_parser("seed-wiki", help="Seed the DF Coppermind brain from approved wiki sources")

    step = subparsers.add_parser("step", help="Capture and request one model decision")
    step.add_argument("--live", action="store_true", help="Actually execute the decision")

    run = subparsers.add_parser("run", help="Run the autonomous supervisor")
    run.add_argument("--live", action="store_true", help="Actually send inputs to Dwarf Fortress")
    run.add_argument("--steps", type=int, default=None)
    run.add_argument("--resume", type=Path, default=None, help="Resume an existing run directory")
    return parser


def doctor(root: Path, config_path: Path | None) -> int:
    config = load_config(config_path)
    status = executable_status(config)
    checks = {
        "Windows": sys.platform == "win32",
        "Codex CLI": bool(status["codex"]),
        "FFmpeg": bool(status["ffmpeg"]),
        "Coppermind source": bool(discover_coppermind_source(root)),
        "Decision schema": (root / "schemas" / "decision.schema.json").exists(),
        f"Dwarf Fortress executable ({status['game_executable'] or 'not found'})": bool(status["game_exists"]),
    }
    game_window_found = False
    try:
        window = find_unique_window(config.game.title_pattern, str(status["game_executable"]))
        checks[f"Dwarf Fortress window ({window.title})"] = True
        game_window_found = True
    except RuntimeError:
        checks["Dwarf Fortress window"] = False

    for name, passed in checks.items():
        print(f"[{'OK' if passed else 'MISSING'}] {name}")
    if not game_window_found:
        print("\nDwarf Fortress is not currently visible. Install/start it before capture or live-run tests.")
    core_ready = all(value for name, value in checks.items() if not name.startswith("Dwarf Fortress window"))
    return 0 if core_ready else 1


def main() -> None:
    args = build_parser().parse_args()
    root = project_root()
    config = load_config(args.config)

    if args.command == "doctor":
        raise SystemExit(doctor(root, args.config))
    if args.command == "windows":
        for window in visible_windows():
            print(f"0x{window.hwnd:08X}  {window.title}  [{window.process_path or 'unknown process'}]")
        return
    if args.command == "capture":
        game_executable = discover_game_executable(config.game.executable)
        window = find_unique_window(config.game.title_pattern, game_executable)
        destination = root / "runs" / "manual_capture.png"
        print(capture_window(window, destination))
        return
    if args.command == "seed-wiki":
        print(CodexRunner(root, config).seed_wiki())
        return
    if args.command in {"step", "run"}:
        one_step = args.command == "step"
        supervisor = Supervisor(
            root,
            config,
            live=args.live,
            max_steps=getattr(args, "steps", None),
            run_dir=getattr(args, "resume", None),
        )
        run_dir = supervisor.run(one_step=one_step)
        print(f"Run artifacts: {run_dir}")
        if not args.live:
            print("Dry-run only: no game input was sent. Add --live to execute actions.")
        return


if __name__ == "__main__":
    main()
