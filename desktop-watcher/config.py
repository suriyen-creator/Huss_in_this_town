from __future__ import annotations

import json
import time
from dataclasses import dataclass, asdict
from pathlib import Path
from typing import Dict, Any

CONFIG_DIR = Path.home() / ".config" / "huss-watcher"
CONFIG_FILE = CONFIG_DIR / "config.json"
STATS_FILE = CONFIG_DIR / "stats.json"

PROJECT_ROOT = Path(__file__).resolve().parent.parent
HUSS_SOUND_DIR = PROJECT_ROOT / "Huss_sound"
FALLBACK_SOUND_DIR = PROJECT_ROOT / "extension" / "assets" / "sounds"

HUSS_SEQUENCE = ["huss1", "huss2", "huss3"]


@dataclass
class WatcherSettings:
    enabled: bool = True
    volume: float = 0.85
    play_intro: bool = True
    overlap_audio: bool = False
    watch_shorts: bool = True
    watch_vibe_coding: bool = True
    watch_chess: bool = True
    watch_all_windows: bool = False
    vibe_on_screen_jump: bool = True
    vibe_on_ai_finish: bool = True
    vibe_on_file_save: bool = True
    watch_dir: str = ""
    poll_interval_ms: int = 250
    cooldown_ms: int = 550
    sensitivity: float = 0.24  # 0.10 (very sensitive) .. 0.50 (only huge jumps)
    streak_timeout_sec: int = 15
    show_osd_notification: bool = True
    language: str = "both"  # "both" | "th" | "en"


@dataclass
class WatcherStats:
    current_streak: int = 0
    best_streak: int = 0
    total_count: int = 0
    shorts_count: int = 0
    vibe_count: int = 0
    last_huss_ts: float = 0.0


def load_settings() -> WatcherSettings:
    if not CONFIG_FILE.exists():
        return WatcherSettings()
    try:
        raw = json.loads(CONFIG_FILE.read_text(encoding="utf-8"))
        defaults = asdict(WatcherSettings())
        for k, v in raw.items():
            if k in defaults and type(v) is type(defaults[k]):
                defaults[k] = v
            elif k == "volume" and isinstance(v, (int, float)):
                defaults[k] = float(min(1.0, max(0.0, v)))
            elif k == "sensitivity" and isinstance(v, (int, float)):
                defaults[k] = float(min(0.6, max(0.08, v)))
        return WatcherSettings(**defaults)
    except Exception:
        return WatcherSettings()


def save_settings(settings: WatcherSettings) -> None:
    CONFIG_DIR.mkdir(parents=True, exist_ok=True)
    CONFIG_FILE.write_text(json.dumps(asdict(settings), indent=2), encoding="utf-8")


def load_stats() -> WatcherStats:
    if not STATS_FILE.exists():
        return WatcherStats()
    try:
        raw = json.loads(STATS_FILE.read_text(encoding="utf-8"))
        defaults = asdict(WatcherStats())
        for k in defaults:
            if k in raw:
                defaults[k] = raw[k]
        return WatcherStats(**defaults)
    except Exception:
        return WatcherStats()


def save_stats(stats: WatcherStats) -> None:
    CONFIG_DIR.mkdir(parents=True, exist_ok=True)
    STATS_FILE.write_text(json.dumps(asdict(stats), indent=2), encoding="utf-8")


def compute_next_stats(
    stats: WatcherStats,
    category: str,
    now_ts: float | None = None,
    streak_timeout_sec: int = 15,
) -> WatcherStats:
    now = time.time() if now_ts is None else now_ts
    within = stats.last_huss_ts > 0 and (now - stats.last_huss_ts) <= max(2, streak_timeout_sec)
    next_streak = stats.current_streak + 1 if within else 1
    next_best = max(stats.best_streak, next_streak)
    return WatcherStats(
        current_streak=next_streak,
        best_streak=next_best,
        total_count=stats.total_count + 1,
        shorts_count=stats.shorts_count + (1 if category == "shorts" else 0),
        vibe_count=stats.vibe_count + (1 if category == "vibe" else 0),
        last_huss_ts=now,
    )


def resolve_sound_paths() -> Dict[str, Path]:
    base = HUSS_SOUND_DIR if HUSS_SOUND_DIR.exists() else FALLBACK_SOUND_DIR
    return {
        "intro": base / "in_this_town.mp3",
        "huss1": base / "Huss1.mp3",
        "huss2": base / "Huss2.mp3",
        "huss3": base / "Huss3.mp3",
    }
