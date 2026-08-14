import json
from pathlib import Path

from dfai.config import AppConfig
from dfai.supervisor import Supervisor


def test_resume_reuses_run_and_preserves_artifact_names(tmp_path: Path) -> None:
    run_dir = tmp_path / "runs" / "existing"
    (run_dir / "screens").mkdir(parents=True)
    (run_dir / "decisions").mkdir()
    (run_dir / "state.json").write_text(json.dumps({"step": 8}), encoding="utf-8")
    (run_dir / "recording.mp4").write_bytes(b"existing")
    (run_dir / "screens" / "step_00008.png").write_bytes(b"existing")

    supervisor = Supervisor(tmp_path, AppConfig(), live=False, run_dir=run_dir)

    assert supervisor.run_dir == run_dir.resolve()
    assert supervisor._recording_path().name == "recording_001.mp4"
    assert supervisor._step_artifact(supervisor.screens_dir, 8, ".png").name == "step_00008_retry01.png"