from __future__ import annotations

import json
import threading
import time
from pathlib import Path
from typing import Any, Iterable


class MetricsWriter:
    """Buffered JSONL writer with background flush thread."""

    def __init__(self, path: str | Path, flush_interval: float = 1.0, max_buffer: int = 128):
        self._path = Path(path)
        self._path.parent.mkdir(parents=True, exist_ok=True)
        self._flush_interval = flush_interval
        self._max_buffer = max(1, max_buffer)
        self._buffer: list[dict[str, Any]] = []
        self._buffer_lock = threading.Lock()
        self._flush_event = threading.Event()
        self._stop_event = threading.Event()
        self._file = self._path.open("a", encoding="utf-8")
        self._thread = threading.Thread(target=self._run, daemon=True)
        self._thread.start()

    def write(self, record: dict[str, Any]) -> None:
        with self._buffer_lock:
            self._buffer.append(record)
            should_flush = len(self._buffer) >= self._max_buffer
        if should_flush:
            self._flush_event.set()

    def flush(self) -> None:
        data: list[dict[str, Any]]
        with self._buffer_lock:
            if not self._buffer:
                return
            data = list(self._buffer)
            self._buffer.clear()
        for entry in data:
            self._file.write(json.dumps(entry, separators=(",", ":")) + "\n")
        self._file.flush()

    def close(self) -> None:
        self._stop_event.set()
        self._flush_event.set()
        self._thread.join(timeout=5)
        self.flush()
        self._file.close()

    def __enter__(self) -> "MetricsWriter":
        return self

    def __exit__(self, exc_type, exc, tb) -> None:
        self.close()

    def _run(self) -> None:
        while not self._stop_event.is_set():
            triggered = self._flush_event.wait(timeout=self._flush_interval)
            if triggered:
                self._flush_event.clear()
            self.flush()
