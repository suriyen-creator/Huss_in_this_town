from __future__ import annotations

import ctypes
import json
import os
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Optional, Tuple


@dataclass
class ActiveWindowInfo:
    win_class: str
    win_title: str
    x: int
    y: int
    width: int
    height: int

    @property
    def geometry_str(self) -> Optional[str]:
        if self.width > 50 and self.height > 50:
            return f"{self.x},{self.y} {self.width}x{self.height}"
        return None

    @property
    def rect_tuple(self) -> Optional[Tuple[int, int, int, int]]:
        if self.width > 50 and self.height > 50:
            return (self.x, self.y, self.width, self.height)
        return None


IDE_CLASSES = (
    "code",
    "vscodium",
    "cursor",
    "windsurf",
    "zed",
    "antigravity",
    "jetbrains",
    "pycharm",
    "webstorm",
    "intellij",
    "goland",
    "rustrover",
    "sublime_text",
    "devenv",
)

TERMINAL_CLASSES = (
    "kitty",
    "alacritty",
    "wezterm",
    "foot",
    "ghostty",
    "konsole",
    "gnome-terminal",
    "terminator",
    "tilix",
    "xterm",
    "windowsterminal",
    "wt.exe",
    "powershell",
    "pwsh",
    "cmd.exe",
    "mintty",
    "conemu",
    "hyper",
)

AI_WEB_KEYWORDS = (
    "chatgpt",
    "claude",
    "gemini",
    "deepseek",
    "copilot",
    "perplexity",
    "ai studio",
    "aistudio",
    "v0.dev",
    "lovable",
    "bolt.new",
    "replit",
    "antigravity",
)


def classify_window(win_class: str, win_title: str) -> Tuple[str, str]:
    """
    Classify active window into:
      ("shorts", platform) | ("vibe", app) | ("other", win_class)
    """
    cls = (win_class or "").lower()
    title = (win_title or "").lower()

    # 1. Phone mirror or dedicated short-video window
    if "scrcpy" in cls or "scrcpy" in title:
        return "shorts", "scrcpy"
    if "tiktok" in cls or "tiktok" in title:
        return "shorts", "tiktok"
    if "youtube" in title and ("shorts" in title or "#shorts" in title):
        return "shorts", "youtube"
    if "instagram" in title and ("reel" in title or "reels" in title):
        return "shorts", "instagram"
    if "facebook" in title and ("reel" in title or "reels" in title):
        return "shorts", "facebook"
    if "chess.com" in title:
        return "chess", "chess.com"

    # 2. Vibe coding: terminals, IDEs, and AI coding web apps
    for term in TERMINAL_CLASSES:
        if term in cls:
            return "vibe", term.replace(".exe", "")

    for ide in IDE_CLASSES:
        if ide in cls:
            return "vibe", ide

    if "nvim" in title or "neovim" in title or "visual studio code" in title:
        return "vibe", "editor"

    for ai_kw in AI_WEB_KEYWORDS:
        if ai_kw in title:
            return "vibe", ai_kw

    return "other", cls or "unknown"


def _hyprland_env() -> dict[str, str]:
    env = os.environ.copy()
    if env.get("HYPRLAND_INSTANCE_SIGNATURE"):
        return env
    hypr_root = Path(f"/run/user/{os.getuid()}/hypr")
    if hypr_root.exists():
        dirs = [p for p in hypr_root.iterdir() if p.is_dir()]
        if dirs:
            dirs.sort(key=lambda p: p.stat().st_mtime, reverse=True)
            env["HYPRLAND_INSTANCE_SIGNATURE"] = dirs[0].name
    return env


def get_active_window_hyprland() -> Optional[ActiveWindowInfo]:
    try:
        res = subprocess.run(
            ["hyprctl", "activewindow", "-j"],
            capture_output=True,
            text=True,
            timeout=0.5,
            env=_hyprland_env(),
        )
        if res.returncode != 0 or not res.stdout.strip():
            return None
        data = json.loads(res.stdout)
        if not isinstance(data, dict) or not data.get("class"):
            return None
        at = data.get("at") or [0, 0]
        size = data.get("size") or [0, 0]
        return ActiveWindowInfo(
            win_class=str(data.get("class") or ""),
            win_title=str(data.get("title") or ""),
            x=int(at[0]),
            y=int(at[1]),
            width=int(size[0]),
            height=int(size[1]),
        )
    except Exception:
        return None


def get_active_window_win32() -> Optional[ActiveWindowInfo]:
    """Query active window class/exe, title, and bounds on Windows via ctypes."""
    try:
        user32 = ctypes.windll.user32
        kernel32 = ctypes.windll.kernel32

        hwnd = user32.GetForegroundWindow()
        if not hwnd:
            return None

        length = user32.GetWindowTextLengthW(hwnd)
        title_buf = ctypes.create_unicode_buffer(length + 1)
        user32.GetWindowTextW(hwnd, title_buf, length + 1)
        title = title_buf.value

        class _Rect(ctypes.Structure):
            _fields_ = [
                ("left", ctypes.c_long),
                ("top", ctypes.c_long),
                ("right", ctypes.c_long),
                ("bottom", ctypes.c_long),
            ]

        rect = _Rect()
        user32.GetWindowRect(hwnd, ctypes.byref(rect))
        width = max(0, int(rect.right - rect.left))
        height = max(0, int(rect.bottom - rect.top))

        pid = ctypes.c_ulong(0)
        user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
        exe_name = ""
        if pid.value:
            PROCESS_QUERY_LIMITED_INFORMATION = 0x1000
            handle = kernel32.OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION, False, pid.value)
            if handle:
                try:
                    exe_buf = ctypes.create_unicode_buffer(512)
                    size = ctypes.c_ulong(512)
                    if kernel32.QueryFullProcessImageNameW(handle, 0, exe_buf, ctypes.byref(size)):
                        exe_name = os.path.basename(exe_buf.value)
                finally:
                    kernel32.CloseHandle(handle)

        return ActiveWindowInfo(
            win_class=exe_name,
            win_title=title,
            x=int(rect.left),
            y=int(rect.top),
            width=width,
            height=height,
        )
    except Exception:
        return None


def get_active_window() -> Optional[ActiveWindowInfo]:
    if sys.platform == "win32":
        return get_active_window_win32()
    return get_active_window_hyprland()
