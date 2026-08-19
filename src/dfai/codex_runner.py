from __future__ import annotations

from pathlib import Path
import subprocess

from .config import AppConfig
from .decision import Decision


class CodexRunner:
    def __init__(self, root: Path, config: AppConfig) -> None:
        self.root = root
        self.config = config
        self.schema = root / "schemas" / "decision.schema.json"
        self.prompt_template = (root / "prompts" / "overseer.md").read_text(encoding="utf-8")

    def decide(self, screenshot: Path, context: str, output: Path) -> Decision:
        prompt = self.prompt_template.replace("{context}", context)
        command = [
            self.config.codex.command,
            "exec",
            "--ephemeral",
            "--sandbox", "read-only",
            "--model", self.config.codex.model,
            "--image", str(screenshot),
            "--output-schema", str(self.schema),
            "--output-last-message", str(output),
            "-c", f'model_reasoning_effort="{self.config.codex.reasoning_effort}"',
            "-c", f'mcp_servers.coppermind.env.COPPERMIND_PROJECT="{self.config.codex.coppermind_project}"',
            "-c", 'mcp_servers.coppermind.default_tools_approval_mode="approve"',
            "-",
        ]
        result = subprocess.run(
            command,
            cwd=self.root,
            input=prompt,
            text=True,
            encoding="utf-8",
            errors="replace",
            capture_output=True,
            timeout=self.config.run.decision_timeout_seconds,
        )
        if result.returncode != 0:
            raise RuntimeError(f"Codex decision failed ({result.returncode}): {result.stderr[-4000:]}")
        if not output.exists():
            raise RuntimeError("Codex did not write the structured decision output")
        return Decision.from_path(output, self.config.run.max_actions_per_decision)

    def seed_wiki(self) -> str:
        prompt = (self.root / "prompts" / "seed_wiki.md").read_text(encoding="utf-8")
        command = [
            self.config.codex.command,
            "exec",
            "--ephemeral",
            "--sandbox", "read-only",
            "-c", 'web_search="live"',
            "-c", f'mcp_servers.coppermind.env.COPPERMIND_PROJECT="{self.config.codex.coppermind_project}"',
            "-c", 'mcp_servers.coppermind.default_tools_approval_mode="approve"',
            "-",
        ]
        result = subprocess.run(
            command,
            cwd=self.root,
            input=prompt,
            text=True,
            encoding="utf-8",
            errors="replace",
            capture_output=True,
            timeout=max(self.config.run.decision_timeout_seconds, 1200),
        )
        if result.returncode != 0:
            raise RuntimeError(f"Wiki seeding failed ({result.returncode}): {result.stderr[-4000:]}")
        return result.stdout.strip()

