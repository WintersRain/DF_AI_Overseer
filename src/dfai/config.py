from __future__ import annotations

from dataclasses import dataclass, field
import os
from pathlib import Path
import shutil
import string
import tomllib


@dataclass(frozen=True)
class GameConfig:
    title_pattern: str = r"^Dwarf Fortress$"
    executable: str = ""


@dataclass(frozen=True)
class RunConfig:
    max_steps: int = 2000
    max_actions_per_decision: int = 4
    capture_delay_seconds: float = 0.8
    decision_timeout_seconds: int = 600
    minimum_confidence: float = 0.45
    run_root: str = "runs"


@dataclass(frozen=True)
class RecordingConfig:
    enabled: bool = True
    fps: int = 10
    ffmpeg_command: str = "ffmpeg"


@dataclass(frozen=True)
class CodexConfig:
    command: str = "codex.cmd"
    model: str = "gpt-5.6-luna"
    reasoning_effort: str = "low"
    coppermind_project: str = "dwarf-fortress-ai"


@dataclass(frozen=True)
class WikiConfig:
    allowed_domains: tuple[str, ...] = (
        "dwarffortresswiki.org",
        "new.dwarffortresswiki.org",
        "bay12games.com",
    )


@dataclass(frozen=True)
class AppConfig:
    game: GameConfig = field(default_factory=GameConfig)
    run: RunConfig = field(default_factory=RunConfig)
    recording: RecordingConfig = field(default_factory=RecordingConfig)
    codex: CodexConfig = field(default_factory=CodexConfig)
    wiki: WikiConfig = field(default_factory=WikiConfig)


def _section(data: dict, name: str) -> dict:
    value = data.get(name, {})
    if not isinstance(value, dict):
        raise ValueError(f"[{name}] must be a TOML table")
    return value


def load_config(path: Path | str | None = None) -> AppConfig:
    config_path = Path(path or "config.toml")
    if not config_path.exists():
        example = config_path.with_name("config.example.toml")
        if not example.exists():
            return AppConfig()
        config_path = example

    with config_path.open("rb") as handle:
        data = tomllib.load(handle)

    wiki_data = _section(data, "wiki")
    domains = tuple(wiki_data.get("allowed_domains", WikiConfig().allowed_domains))
    config = AppConfig(
        game=GameConfig(**_section(data, "game")),
        run=RunConfig(**_section(data, "run")),
        recording=RecordingConfig(**_section(data, "recording")),
        codex=CodexConfig(**_section(data, "codex")),
        wiki=WikiConfig(allowed_domains=domains),
    )
    if config.run.max_actions_per_decision < 1 or config.run.max_actions_per_decision > 8:
        raise ValueError("max_actions_per_decision must be between 1 and 8")
    if not 0 <= config.run.minimum_confidence <= 1:
        raise ValueError("minimum_confidence must be between 0 and 1")
    return config


def discover_game_executable(configured: str = "") -> str:
    """Resolve a configured executable or search common Steam roots on every drive."""
    if configured:
        configured_path = Path(configured)
        if configured_path.is_file():
            return str(configured_path.resolve())

    relative_candidates = (
        Path("Steam/steamapps/common/Dwarf Fortress/Dwarf Fortress.exe"),
        Path("SteamLibrary/steamapps/common/Dwarf Fortress/Dwarf Fortress.exe"),
        Path("Program Files (x86)/Steam/steamapps/common/Dwarf Fortress/Dwarf Fortress.exe"),
        Path("Program Files/Steam/steamapps/common/Dwarf Fortress/Dwarf Fortress.exe"),
    )
    for letter in string.ascii_uppercase:
        drive = Path(f"{letter}:/")
        if not drive.exists():
            continue
        for relative in relative_candidates:
            candidate = drive / relative
            if candidate.is_file():
                return str(candidate.resolve())
    return ""


def discover_coppermind_source(project_root: Path) -> str:
    """Find Coppermind from COPPERMIND_HOME or a sibling checkout."""
    candidates: list[Path] = []
    configured = os.environ.get("COPPERMIND_HOME", "").strip()
    if configured:
        candidates.append(Path(configured))
    candidates.append(project_root.parent / "coppermind")
    for candidate in candidates:
        source = candidate / "src" / "server.py"
        if source.is_file():
            return str(source.resolve())
    return ""


def executable_status(config: AppConfig) -> dict[str, str | bool]:
    game_executable = discover_game_executable(config.game.executable)
    return {
        "codex": shutil.which(config.codex.command) or "",
        "ffmpeg": shutil.which(config.recording.ffmpeg_command) or "",
        "game_executable": game_executable,
        "game_configured": bool(config.game.executable),
        "game_exists": bool(game_executable),
    }

