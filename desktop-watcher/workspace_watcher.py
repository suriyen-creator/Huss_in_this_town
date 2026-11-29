from __future__ import annotations

import os
import time
from pathlib import Path
from typing import Dict, Optional

CODE_EXTENSIONS = {
    ".py", ".js", ".ts", ".tsx", ".jsx", ".html", ".css", ".scss",
    ".rs", ".go", ".java", ".c", ".cpp", ".h", ".hpp", ".json", ".md",
    ".sh", ".yaml", ".yml", ".toml", ".sql", ".vue", ".svelte",
}

IGNORED_DIRS = {
    ".git", "node_modules", "__pycache__", ".venv", "venv", "dist", "build", ".next", "target"
}


class WorkspaceFileWatcher:
    """Lightweight poller that detects code file modifications during vibe coding."""

    def __init__(self, watch_dir: str = "", debounce_sec: float = 2.2) -> None:
        self.watch_dir: Optional[Path] = Path(watch_dir).expanduser().resolve() if watch_dir else None
        self.debounce_sec = debounce_sec
        self._mtimes: Dict[str, float] = {}
        self._last_trigger_ts = 0.0
        self._initialized = False

    def set_dir(self, watch_dir: str) -> None:
        new_path = Path(watch_dir).expanduser().resolve() if watch_dir else None
        if new_path != self.watch_dir:
            self.watch_dir = new_path
            self._mtimes.clear()
            self._initialized = False

    def _scan_files(self) -> Dict[str, float]:
        if not self.watch_dir or not self.watch_dir.exists():
            return {}
        snapshot: Dict[str, float] = {}
        for root, dirs, files in os.walk(self.watch_dir):
            dirs[:] = [d for d in dirs if d not in IGNORED_DIRS and not d.startswith(".")]
            for name in files:
                ext = os.path.splitext(name)[1].lower()
                if ext not in CODE_EXTENSIONS:
                    continue
                full = os.path.join(root, name)
                try:
                    snapshot[full] = os.stat(full).st_mtime
                except OSError:
                    continue
        return snapshot

    def poll_changed(self, now_ts: Optional[float] = None) -> Optional[str]:
        if not self.watch_dir or not self.watch_dir.exists():
            return None

        now = time.monotonic() if now_ts is None else now_ts
        current = self._scan_files()

        if not self._initialized:
            self._mtimes = current
            self._initialized = True
            return None

        changed_file: Optional[str] = None
        for path, mtime in current.items():
            prev = self._mtimes.get(path)
            if prev is None or mtime > prev + 0.001:
                changed_file = os.path.basename(path)
                break

        self._mtimes = current

        if changed_file and (now - self._last_trigger_ts) >= self.debounce_sec:
            self._last_trigger_ts = now
            return changed_file

        return None
