from __future__ import annotations

import shutil
import subprocess
from pathlib import Path
from typing import Callable, Optional

from config import PROJECT_ROOT, WatcherStats

ICON_PATH = PROJECT_ROOT / "extension" / "assets" / "icons" / "icon-128.png"
NOTIFY_REPLACE_ID = "98421"

_osd_callback: Optional[Callable[[str, str], None]] = None


def set_osd_callback(cb: Optional[Callable[[str, str], None]]) -> None:
    """Allow GUI (e.g. Tkinter on Windows) to render an instant floating combo toast."""
    global _osd_callback
    _osd_callback = cb


def get_tier_label(streak: int, language: str = "both") -> str:
    if streak >= 20:
        return "👑 GODLIKE HUSS!" if language == "en" else "👑 เทพเจ้า HUSS!" if language == "th" else "👑 GODLIKE / เทพเจ้า!"
    if streak >= 10:
        return "🚀 ULTRA COMBO!" if language == "en" else "🚀 อัลตร้าคอมโบ!" if language == "th" else "🚀 ULTRA / รัวจัด!"
    if streak >= 5:
        return "💥 MEGA COMBO!" if language == "en" else "💥 เมก้าคอมโบ!" if language == "th" else "💥 MEGA / คอมโบ!"
    if streak >= 3:
        return "⚡ ON FIRE!" if language == "en" else "⚡ ต่อเนื่อง!" if language == "th" else "⚡ STREAK / ต่อเนื่อง!"
    return "🔥 HUSS COMBO" if language == "en" else "🔥 สะสมคอมโบ" if language == "th" else "🔥 COMBO / คอมโบ"


def show_combo_notification(
    stats: WatcherStats,
    category: str,
    reason: str = "",
    language: str = "both",
) -> None:
    tier = get_tier_label(stats.current_streak, language)
    tag = "🎬 Shorts" if category == "shorts" else "♟️ Chess.com" if category == "chess" else "💻 Vibe Coding" if category == "vibe" else "🖥️ Screen"
    title = f"{tier} x{stats.current_streak}"

    if language == "th":
        body = f"{tag} • สูงสุด: x{stats.best_streak} • รวม: {stats.total_count}"
    elif language == "en":
        body = f"{tag} • Best: x{stats.best_streak} • Total: {stats.total_count}"
    else:
        body = f"{tag} • Best: x{stats.best_streak} • รวม: {stats.total_count}"

    if reason:
        body += f" ({reason})"

    if _osd_callback is not None:
        try:
            _osd_callback(title, body)
        except Exception:
            pass

    if not shutil.which("notify-send"):
        return

    cmd = [
        "notify-send",
        "-a",
        "HUSS Watcher",
        "-r",
        NOTIFY_REPLACE_ID,
        "-t",
        "2200",
        "-u",
        "low",
    ]
    if ICON_PATH.exists():
        cmd.extend(["-i", str(ICON_PATH)])
    cmd.extend([title, body])

    try:
        subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    except Exception:
        pass
