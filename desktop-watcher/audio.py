from __future__ import annotations

import ctypes
import queue
import shutil
import subprocess
import sys
import threading
import time
from pathlib import Path
from typing import Optional

from config import HUSS_SEQUENCE, resolve_sound_paths


class _WinMciWorker:
    """Dedicated single-thread worker for Windows winmm mciSendStringW MP3 playback."""

    def __init__(self) -> None:
        self._q: queue.Queue = queue.Queue()
        self._alias_seq = 0
        self._active_aliases: list[str] = []
        self._thread = threading.Thread(target=self._loop, daemon=True)
        self._thread.start()

    @staticmethod
    def _mci(cmd: str) -> int:
        return int(ctypes.windll.winmm.mciSendStringW(cmd, None, 0, 0))

    def _stop_all(self) -> None:
        for alias in self._active_aliases:
            self._mci(f"stop {alias}")
            self._mci(f"close {alias}")
        self._active_aliases.clear()

    def _cleanup_finished(self) -> None:
        buf = ctypes.create_unicode_buffer(64)
        remaining: list[str] = []
        for alias in self._active_aliases:
            rc = ctypes.windll.winmm.mciSendStringW(f"status {alias} mode", buf, 64, 0)
            if rc == 0 and buf.value.lower() == "playing":
                remaining.append(alias)
            else:
                self._mci(f"close {alias}")
        self._active_aliases = remaining

    def _loop(self) -> None:
        while True:
            item = self._q.get()
            if item is None:
                self._stop_all()
                break
            action = item[0]
            if action == "stop":
                self._stop_all()
            elif action == "play":
                _, path_str, volume, overlap = item
                if not overlap:
                    self._stop_all()
                else:
                    self._cleanup_finished()

                self._alias_seq += 1
                alias = f"huss_{self._alias_seq}"
                safe_path = path_str.replace('"', "")
                if self._mci(f'open "{safe_path}" type mpegvideo alias {alias}') == 0:
                    vol_mci = int(round(min(1.0, max(0.0, volume)) * 1000))
                    self._mci(f"setaudio {alias} volume to {vol_mci}")
                    self._mci(f"play {alias}")
                    self._active_aliases.append(alias)

    def play(self, path: Path, volume: float, overlap: bool) -> None:
        self._q.put(("play", str(path), volume, overlap))

    def stop(self) -> None:
        self._q.put(("stop",))


class DesktopAudioPlayer:
    """Plays intro & looping Huss1-2-3 sounds with Stop & Replay support (Linux + Windows)."""

    def __init__(self) -> None:
        self.sounds = resolve_sound_paths()
        self.backend = self._detect_backend()
        self._lock = threading.Lock()
        self._proc: Optional[subprocess.Popen] = None
        self._win_mci: Optional[_WinMciWorker] = _WinMciWorker() if self.backend == "winmm" else None
        self._seq_idx = 0
        self._last_play_ts = 0.0

    @staticmethod
    def _detect_backend() -> str:
        if shutil.which("ffplay"):
            return "ffplay"
        if shutil.which("mpv"):
            return "mpv"
        if sys.platform != "win32" and shutil.which("paplay"):
            return "paplay"
        if sys.platform == "win32":
            return "winmm"
        return ""

    def reset_sequence(self) -> None:
        with self._lock:
            self._seq_idx = 0

    def stop_current(self) -> None:
        with self._lock:
            self._stop_current_locked()

    def _stop_current_locked(self) -> None:
        if self._win_mci is not None:
            self._win_mci.stop()
        if self._proc is not None and self._proc.poll() is None:
            try:
                self._proc.terminate()
                self._proc.wait(timeout=0.15)
            except Exception:
                try:
                    self._proc.kill()
                except Exception:
                    pass
        self._proc = None

    def _build_cmd(self, file_path: Path, volume: float) -> list[str]:
        vol = min(1.0, max(0.0, float(volume)))
        if self.backend == "ffplay":
            return [
                "ffplay",
                "-nodisp",
                "-autoexit",
                "-loglevel",
                "quiet",
                "-af",
                f"volume={vol:.2f}",
                str(file_path),
            ]
        if self.backend == "mpv":
            return [
                "mpv",
                "--no-video",
                "--really-quiet",
                f"--volume={int(round(vol * 100))}",
                str(file_path),
            ]
        if self.backend == "paplay":
            pa_vol = int(round(vol * 65536))
            return ["paplay", f"--volume={pa_vol}", str(file_path)]
        return []

    def play_key(
        self,
        key: str,
        volume: float = 0.85,
        overlap: bool = False,
        cooldown_ms: int = 0,
    ) -> bool:
        path = self.sounds.get(key)
        if not path or not path.exists() or not self.backend:
            return False

        now = time.monotonic() * 1000.0
        with self._lock:
            if cooldown_ms > 0 and (now - self._last_play_ts) < cooldown_ms:
                return False

            if self.backend == "winmm" and self._win_mci is not None:
                self._win_mci.play(path, volume, overlap)
                self._last_play_ts = time.monotonic() * 1000.0
                return True

            if not overlap:
                self._stop_current_locked()

            cmd = self._build_cmd(path, volume)
            if not cmd:
                return False

            popen_kwargs: dict = {
                "stdout": subprocess.DEVNULL,
                "stderr": subprocess.DEVNULL,
            }
            if sys.platform == "win32":
                popen_kwargs["creationflags"] = getattr(subprocess, "CREATE_NO_WINDOW", 0x08000000)

            self._proc = subprocess.Popen(cmd, **popen_kwargs)
            self._last_play_ts = time.monotonic() * 1000.0
            return True

    def play_intro(self, volume: float = 0.85, overlap: bool = False) -> bool:
        return self.play_key("intro", volume=volume, overlap=overlap, cooldown_ms=0)

    def play_next_huss(
        self,
        volume: float = 0.85,
        overlap: bool = False,
        cooldown_ms: int = 500,
    ) -> tuple[bool, str]:
        with self._lock:
            key = HUSS_SEQUENCE[self._seq_idx % len(HUSS_SEQUENCE)]
        played = self.play_key(key, volume=volume, overlap=overlap, cooldown_ms=cooldown_ms)
        if played:
            with self._lock:
                self._seq_idx = (self._seq_idx + 1) % len(HUSS_SEQUENCE)
        return played, key
