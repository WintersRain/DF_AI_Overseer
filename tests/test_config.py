from pathlib import Path

from dfai.config import discover_coppermind_source, discover_game_executable, load_config


def test_example_config_loads() -> None:
    root = Path(__file__).resolve().parents[1]
    config = load_config(root / "config.example.toml")
    assert config.game.title_pattern.startswith("^Dwarf Fortress")
    assert config.codex.coppermind_project == "dwarf-fortress-ai"
    assert config.codex.model == "gpt-5.6-luna"
    assert config.codex.reasoning_effort == "low"
    assert config.run.max_actions_per_decision == 4
    assert "dwarffortresswiki.org" in config.wiki.allowed_domains


def test_configured_game_executable_wins(tmp_path: Path) -> None:
    executable = tmp_path / "Dwarf Fortress.exe"
    executable.touch()
    assert discover_game_executable(str(executable)) == str(executable.resolve())


def test_coppermind_home_is_portable(tmp_path: Path, monkeypatch) -> None:
    coppermind = tmp_path / "memory"
    source = coppermind / "src" / "server.py"
    source.parent.mkdir(parents=True)
    source.touch()
    monkeypatch.setenv("COPPERMIND_HOME", str(coppermind))

    assert discover_coppermind_source(tmp_path / "overseer") == str(source.resolve())
