from pathlib import Path

from dfai.config import load_config


def test_example_config_loads() -> None:
    root = Path(__file__).resolve().parents[1]
    config = load_config(root / "config.example.toml")
    assert config.game.title_pattern.startswith("^Dwarf Fortress")
    assert config.codex.coppermind_project == "dwarf-fortress-ai"
    assert config.run.max_actions_per_decision == 4
    assert "dwarffortresswiki.org" in config.wiki.allowed_domains
