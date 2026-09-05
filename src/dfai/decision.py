from __future__ import annotations

from dataclasses import dataclass
import json
from pathlib import Path
from typing import Any


ACTION_KINDS = {"click", "key", "hotkey", "type_text", "wait", "none", "stop"}
NAMED_KEYS = {
    "enter", "escape", "space", "tab", "backspace", "delete", "home", "end",
    "pageup", "pagedown", "up", "down", "left", "right", "shift", "ctrl", "alt",
    *(f"f{index}" for index in range(1, 13)),
}


@dataclass(frozen=True)
class Action:
    kind: str
    x: float | None
    y: float | None
    button: str | None
    key: str | None
    keys: tuple[str, ...]
    text: str | None
    seconds: float | None
    description: str

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "Action":
        action = cls(
            kind=str(data["kind"]),
            x=data.get("x"),
            y=data.get("y"),
            button=data.get("button"),
            key=data.get("key"),
            keys=tuple(str(key) for key in data.get("keys", [])),
            text=data.get("text"),
            seconds=data.get("seconds"),
            description=str(data.get("description", "")),
        )
        action.validate()
        return action

    def validate(self) -> None:
        if self.kind not in ACTION_KINDS:
            raise ValueError(f"Unsupported action kind: {self.kind}")
        if self.kind == "click":
            if self.x is None or self.y is None or not (0 <= self.x <= 1 and 0 <= self.y <= 1):
                raise ValueError("click requires normalized x and y coordinates")
            if self.button not in {"left", "right"}:
                raise ValueError("click button must be left or right")
        if self.kind == "key":
            _validate_key(self.key)
        if self.kind == "hotkey":
            if not 1 <= len(self.keys) <= 4:
                raise ValueError("hotkey requires between one and four keys")
            for key in self.keys:
                _validate_key(key)
        if self.kind == "type_text" and not self.text:
            raise ValueError("type_text requires non-empty text")
        if self.kind == "wait" and (self.seconds is None or not 0 <= self.seconds <= 30):
            raise ValueError("wait requires seconds between 0 and 30")


def _validate_key(key: str | None) -> None:
    if not key:
        raise ValueError("key action requires a key")
    lowered = key.lower()
    if lowered not in NAMED_KEYS and len(key) != 1:
        raise ValueError(f"Unsupported key: {key}")


@dataclass(frozen=True)
class Decision:
    observation: str
    phase: str
    objective: str
    rationale: str
    confidence: float
    wiki_queries: tuple[str, ...]
    memory_note: str
    stop_reason: str
    actions: tuple[Action, ...]

    @classmethod
    def from_path(cls, path: Path, max_actions: int) -> "Decision":
        with path.open("r", encoding="utf-8") as handle:
            data = json.load(handle)
        actions = tuple(Action.from_dict(item) for item in data["actions"])
        if len(actions) > max_actions:
            raise ValueError(f"Model returned {len(actions)} actions; limit is {max_actions}")
        confidence = float(data["confidence"])
        if not 0 <= confidence <= 1:
            raise ValueError("confidence must be between 0 and 1")
        return cls(
            observation=str(data["observation"]),
            phase=str(data["phase"]),
            objective=str(data["objective"]),
            rationale=str(data["rationale"]),
            confidence=confidence,
            wiki_queries=tuple(str(item) for item in data["wiki_queries"]),
            memory_note=str(data["memory_note"]),
            stop_reason=str(data["stop_reason"]),
            actions=actions,
        )

    def as_dict(self) -> dict[str, Any]:
        return {
            "observation": self.observation,
            "phase": self.phase,
            "objective": self.objective,
            "rationale": self.rationale,
            "confidence": self.confidence,
            "wiki_queries": list(self.wiki_queries),
            "memory_note": self.memory_note,
            "stop_reason": self.stop_reason,
            "actions": [action.__dict__ | {"keys": list(action.keys)} for action in self.actions],
        }
