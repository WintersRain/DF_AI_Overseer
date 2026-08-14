from __future__ import annotations

from pathlib import Path
import subprocess
import time

from .config import RecordingConfig
from .window import Bounds


class Recorder:
    def __init__(self, config: RecordingConfig, bounds: Bounds, destination: Path) -> None:
        self.config = config
        self.bounds = bounds
        self.destination = destination
        self.process: subprocess.Popen[bytes] | None = None

    def start(self) -> None:
        if not self.config.enabled:
            return
        command = [
            self.config.ffmpeg_command,
            "-y",
            "-f", "gdigrab",
            "-framerate", str(self.config.fps),
            "-offset_x", str(self.bounds.left),
            "-offset_y", str(self.bounds.top),
            "-video_size", f"{self.bounds.width}x{self.bounds.height}",
            "-i", "desktop",
            "-c:v", "libx264",
            "-preset", "ultrafast",
            "-pix_fmt", "yuv420p",
            str(self.destination),
        ]
        self.process = subprocess.Popen(
            command,
            stdin=subprocess.PIPE,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        time.sleep(0.5)
        if self.process.poll() is not None:
            raise RuntimeError("FFmpeg recording process exited during startup")

    def stop(self) -> None:
        if not self.process or self.process.poll() is not None:
            return
        try:
            assert self.process.stdin is not None
            self.process.stdin.write(b"q\n")
            self.process.stdin.flush()
            self.process.wait(timeout=10)
        except (BrokenPipeError, subprocess.TimeoutExpired):
            self.process.terminate()
            self.process.wait(timeout=5)

    def __enter__(self) -> "Recorder":
        self.start()
        return self

    def __exit__(self, *_args: object) -> None:
        self.stop()
