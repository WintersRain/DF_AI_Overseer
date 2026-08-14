import json
from pathlib import Path

import pytest

from dfai.decision import Action, Decision


def test_click_requires_normalized_coordinates() -> None:
    action = Action("click", 1.2, 0.5, "left", None, (), None, None, "bad click")
    with pytest.raises(ValueError, match="normalized"):
        action.validate()


def test_structured_decision_loads(tmp_path: Path) -> None:
    payload = {
        "observation": "Main menu is visible",
        "phase": "startup",
        "objective": "Enter fortress mode",
        "rationale": "The visible button is unambiguous",
        "confidence": 0.98,
        "wiki_queries": [],
        "memory_note": "",
        "stop_reason": "",
        "actions": [{
            "kind": "click",
            "x": 0.5,
            "y": 0.4,
            "button": "left",
            "key": None,
            "keys": [],
            "text": None,
            "seconds": None,
            "description": "Click Fortress Mode",
        }],
    }
    path = tmp_path / "decision.json"
    path.write_text(json.dumps(payload), encoding="utf-8")
    decision = Decision.from_path(path, max_actions=4)
    assert decision.actions[0].kind == "click"
    assert decision.confidence == 0.98


def test_action_batch_limit_is_enforced(tmp_path: Path) -> None:
    action = {
        "kind": "none", "x": None, "y": None, "button": None, "key": None,
        "keys": [], "text": None, "seconds": None, "description": "observe",
    }
    payload = {
        "observation": "", "phase": "unknown", "objective": "", "rationale": "",
        "confidence": 1, "wiki_queries": [], "memory_note": "", "stop_reason": "",
        "actions": [action, action],
    }
    path = tmp_path / "decision.json"
    path.write_text(json.dumps(payload), encoding="utf-8")
    with pytest.raises(ValueError, match="limit"):
        Decision.from_path(path, max_actions=1)
