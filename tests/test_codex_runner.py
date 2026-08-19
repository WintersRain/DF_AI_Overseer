import json
from pathlib import Path
import subprocess

from dfai.codex_runner import CodexRunner
from dfai.config import AppConfig


def test_decide_sends_full_prompt_over_stdin(tmp_path: Path, monkeypatch) -> None:
    (tmp_path / "prompts").mkdir()
    (tmp_path / "schemas").mkdir()
    (tmp_path / "prompts" / "overseer.md").write_text(
        "first line\nledger follows:\n{context}", encoding="utf-8"
    )
    (tmp_path / "schemas" / "decision.schema.json").write_text("{}", encoding="utf-8")
    screenshot = tmp_path / "screen.png"
    screenshot.write_bytes(b"png")
    output = tmp_path / "decision.json"
    config = AppConfig()

    def fake_run(command, **kwargs):
        assert command[-1] == "-"
        assert command[command.index("--model") + 1] == "gpt-5.6-luna"
        assert kwargs["input"] == 'first line\nledger follows:\n{"step": 7}'
        output.write_text(
            json.dumps({
                "observation": "visible screen",
                "phase": "test",
                "objective": "verify transport",
                "rationale": "multiline prompt arrived",
                "confidence": 1,
                "wiki_queries": [],
                "memory_note": "",
                "stop_reason": "",
                "actions": [{
                    "kind": "none",
                    "x": None,
                    "y": None,
                    "button": None,
                    "key": None,
                    "keys": [],
                    "text": None,
                    "seconds": None,
                    "description": "No input needed",
                }],
            }),
            encoding="utf-8",
        )
        return subprocess.CompletedProcess(command, 0, "", "")

    monkeypatch.setattr("dfai.codex_runner.subprocess.run", fake_run)

    decision = CodexRunner(tmp_path, config).decide(screenshot, '{"step": 7}', output)

    assert decision.objective == "verify transport"
