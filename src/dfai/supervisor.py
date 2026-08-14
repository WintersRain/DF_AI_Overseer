from __future__ import annotations

from datetime import datetime
import json
from pathlib import Path
import time

from .audit import AuditLog, read_state, write_state
from .capture import capture_window
from .codex_runner import CodexRunner
from .config import AppConfig, discover_game_executable
from .input import InputExecutor
from .recording import Recorder
from .window import client_bounds, find_unique_window


class Supervisor:
    def __init__(self, root: Path, config: AppConfig, live: bool, max_steps: int | None = None) -> None:
        self.root = root
        self.config = config
        self.live = live
        self.max_steps = max_steps or config.run.max_steps
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        self.run_dir = root / config.run.run_root / timestamp
        self.screens_dir = self.run_dir / "screens"
        self.decisions_dir = self.run_dir / "decisions"
        self.screens_dir.mkdir(parents=True, exist_ok=True)
        self.decisions_dir.mkdir(parents=True, exist_ok=True)
        self.audit = AuditLog(self.run_dir)
        self.state_path = self.run_dir / "state.json"

    def run(self, one_step: bool = False) -> Path:
        game_executable = discover_game_executable(self.config.game.executable)
        if not game_executable:
            raise RuntimeError("Dwarf Fortress executable was not configured or discovered")
        window = find_unique_window(self.config.game.title_pattern, game_executable)
        bounds = client_bounds(window.hwnd)
        executor = InputExecutor(window, self.run_dir, self.live)
        model = CodexRunner(self.root, self.config)
        state = read_state(self.state_path)
        self.audit.write(
            "run_started",
            live=self.live,
            window_title=window.title,
            process_path=window.process_path,
            bounds=bounds.__dict__,
        )

        recorder = Recorder(self.config.recording, window, self.run_dir / "recording.mp4")
        try:
            with recorder:
                for step in range(int(state.get("step", 0)), self.max_steps):
                    if (self.run_dir / "STOP").exists():
                        self.audit.write("stop_file_detected", step=step)
                        break
                    screenshot = self.screens_dir / f"step_{step:05d}.png"
                    decision_path = self.decisions_dir / f"step_{step:05d}.json"
                    capture_window(window, screenshot)
                    context = self._context(state, step)
                    self.audit.write("observation", step=step, screenshot=str(screenshot.relative_to(self.run_dir)))
                    decision = model.decide(screenshot, context, decision_path)
                    self.audit.write("decision", step=step, decision=decision.as_dict())

                    if decision.confidence < self.config.run.minimum_confidence and any(
                        action.kind not in {"none", "wait", "stop"} for action in decision.actions
                    ):
                        self.audit.write(
                            "action_batch_refused",
                            step=step,
                            reason="confidence_below_threshold",
                            confidence=decision.confidence,
                        )
                    else:
                        for index, action in enumerate(decision.actions):
                            executor.execute(action)
                            self.audit.write(
                                "action_executed" if self.live else "action_dry_run",
                                step=step,
                                index=index,
                                action=action.__dict__,
                            )
                            if action.kind == "stop":
                                self.audit.write("model_stopped_run", step=step, reason=decision.stop_reason)
                                return self.run_dir

                    history = list(state.get("history", []))
                    history.append({
                        "step": step,
                        "phase": decision.phase,
                        "objective": decision.objective,
                        "observation": decision.observation,
                        "actions": [action.description for action in decision.actions],
                    })
                    state = {
                        "step": step + 1,
                        "phase": decision.phase,
                        "objective": decision.objective,
                        "history": history[-20:],
                    }
                    write_state(self.state_path, state)
                    if one_step:
                        break
                    time.sleep(self.config.run.capture_delay_seconds)
        except KeyboardInterrupt as error:
            self.audit.write("run_interrupted", reason=str(error))
        except Exception as error:
            self.audit.write("run_error", error=repr(error))
            raise
        finally:
            self.audit.write("run_finished", final_state=state)
        return self.run_dir

    @staticmethod
    def _context(state: dict, step: int) -> str:
        return json.dumps(
            {
                "step": step,
                "phase": state.get("phase", "startup"),
                "current_objective": state.get("objective", "Enter fortress mode and proceed independently"),
                "recent_history": state.get("history", [])[-8:],
                "experiment": {
                    "human_intervention_allowed": False,
                    "reloads_allowed": False,
                    "hidden_state_allowed": False,
                    "site_selection_is_evaluated": True,
                },
            },
            indent=2,
            ensure_ascii=False,
        )
