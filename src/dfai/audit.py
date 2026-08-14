from __future__ import annotations

from datetime import datetime, timezone
import json
from pathlib import Path
from typing import Any


class AuditLog:
    def __init__(self, run_dir: Path) -> None:
        self.run_dir = run_dir
        self.run_dir.mkdir(parents=True, exist_ok=True)
        self.path = run_dir / "audit.jsonl"

    def write(self, event: str, **payload: Any) -> None:
        record = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "event": event,
            **payload,
        }
        with self.path.open("a", encoding="utf-8") as handle:
            handle.write(json.dumps(record, ensure_ascii=False, default=str) + "\n")


def write_state(path: Path, state: dict[str, Any]) -> None:
    temporary = path.with_suffix(".tmp")
    with temporary.open("w", encoding="utf-8") as handle:
        json.dump(state, handle, indent=2, ensure_ascii=False)
    temporary.replace(path)


def read_state(path: Path) -> dict[str, Any]:
    if not path.exists():
        return {"step": 0, "phase": "startup", "history": []}
    with path.open("r", encoding="utf-8") as handle:
        return json.load(handle)
