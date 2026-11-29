from __future__ import annotations

import ctypes
import shutil
import subprocess
import sys
import time
from collections import deque
from dataclasses import dataclass
from typing import Optional, Tuple

import numpy as np


def parse_ppm(raw: bytes, stride: int = 12) -> Optional[np.ndarray]:
    """Parse binary P6 PPM bytes into a downsampled (H, W, 3) float32/uint8 numpy array."""
    if not raw or not raw.startswith(b"P6"):
        return None

    idx = 2
    n = len(raw)
    tokens: list[bytes] = []

    while len(tokens) < 3 and idx < n:
        # Skip whitespace
        while idx < n and raw[idx] in b" \t\r\n":
            idx += 1
        if idx >= n:
            break
        # Skip comment line
        if raw[idx] == ord("#"):
            while idx < n and raw[idx] != ord("\n"):
                idx += 1
            continue
        start = idx
        while idx < n and raw[idx] not in b" \t\r\n#":
            idx += 1
        tokens.append(raw[start:idx])

    if len(tokens) < 3:
        return None

    try:
        width = int(tokens[0])
        height = int(tokens[1])
        maxval = int(tokens[2])
    except ValueError:
        return None

    if width <= 0 or height <= 0 or maxval <= 0:
        return None

    # Single whitespace byte after maxval before raw RGB data
    if idx < n and raw[idx] in b" \t\r\n":
        idx += 1

    expected_bytes = width * height * 3
    if idx + expected_bytes > n:
        return None

    arr = np.frombuffer(raw, dtype=np.uint8, count=expected_bytes, offset=idx)
    img = arr.reshape((height, width, 3))
    step = max(1, int(stride))
    return img[::step, ::step, :].copy()


def capture_frame_grim(geometry: Optional[str] = None, stride: int = 12) -> Optional[np.ndarray]:
    if not shutil.which("grim"):
        return None
    cmd = ["grim", "-t", "ppm"]
    if geometry:
        cmd.extend(["-g", geometry])
    cmd.append("-")
    try:
        res = subprocess.run(cmd, capture_output=True, timeout=1.0)
        if res.returncode != 0:
            return None
        return parse_ppm(res.stdout, stride=stride)
    except Exception:
        return None


def capture_frame_win32(
    rect: Optional[Tuple[int, int, int, int]] = None,
    stride: int = 12,
) -> Optional[np.ndarray]:
    """Capture screen or window region on Windows via mss (if installed) or native ctypes GDI."""
    step = max(1, int(stride))

    # Fast path if mss is installed
    try:
        import mss  # type: ignore

        with mss.mss() as sct:
            if rect and rect[2] > 50 and rect[3] > 50:
                mon = {"left": rect[0], "top": rect[1], "width": rect[2], "height": rect[3]}
            else:
                mon = sct.monitors[1]
            shot = sct.grab(mon)
            arr = np.frombuffer(shot.bgra, dtype=np.uint8).reshape((shot.height, shot.width, 4))
            return arr[::step, ::step, 2::-1].copy()
    except Exception:
        pass

    # Zero-dependency GDI BitBlt fallback
    try:
        user32 = ctypes.windll.user32
        gdi32 = ctypes.windll.gdi32

        if rect and rect[2] > 50 and rect[3] > 50:
            x, y, w, h = rect
        else:
            x, y = 0, 0
            w = int(user32.GetSystemMetrics(0))
            h = int(user32.GetSystemMetrics(1))

        if w <= 0 or h <= 0:
            return None

        class _BitmapInfoHeader(ctypes.Structure):
            _fields_ = [
                ("biSize", ctypes.c_uint32),
                ("biWidth", ctypes.c_int32),
                ("biHeight", ctypes.c_int32),
                ("biPlanes", ctypes.c_uint16),
                ("biBitCount", ctypes.c_uint16),
                ("biCompression", ctypes.c_uint32),
                ("biSizeImage", ctypes.c_uint32),
                ("biXPelsPerMeter", ctypes.c_int32),
                ("biYPelsPerMeter", ctypes.c_int32),
                ("biClrUsed", ctypes.c_uint32),
                ("biClrImportant", ctypes.c_uint32),
            ]

        hdc_screen = user32.GetDC(0)
        hdc_mem = gdi32.CreateCompatibleDC(hdc_screen)
        hbmp = gdi32.CreateCompatibleBitmap(hdc_screen, w, h)
        old_obj = gdi32.SelectObject(hdc_mem, hbmp)

        try:
            SRCCOPY = 0x00CC0020
            gdi32.BitBlt(hdc_mem, 0, 0, w, h, hdc_screen, x, y, SRCCOPY)

            bmi = _BitmapInfoHeader()
            bmi.biSize = ctypes.sizeof(_BitmapInfoHeader)
            bmi.biWidth = w
            bmi.biHeight = -h  # top-down DIB
            bmi.biPlanes = 1
            bmi.biBitCount = 32
            bmi.biCompression = 0  # BI_RGB

            buf = ctypes.create_string_buffer(w * h * 4)
            lines = gdi32.GetDIBits(hdc_mem, hbmp, 0, h, buf, ctypes.byref(bmi), 0)
            if lines <= 0:
                return None

            arr = np.frombuffer(buf, dtype=np.uint8).reshape((h, w, 4))
            return arr[::step, ::step, 2::-1].copy()
        finally:
            gdi32.SelectObject(hdc_mem, old_obj)
            gdi32.DeleteObject(hbmp)
            gdi32.DeleteDC(hdc_mem)
            user32.ReleaseDC(0, hdc_screen)
    except Exception:
        return None


def capture_frame(win_info=None, stride: int = 12) -> Optional[np.ndarray]:
    if sys.platform == "win32":
        rect = win_info.rect_tuple if win_info is not None else None
        return capture_frame_win32(rect=rect, stride=stride)
    geometry = win_info.geometry_str if win_info is not None else None
    return capture_frame_grim(geometry=geometry, stride=stride)


def make_thumbnail(img: np.ndarray, size: int = 16) -> np.ndarray:
    """Compute compact grayscale 16x16 thumbnail for seen-clip deduplication."""
    gray = img.mean(axis=2)
    h, w = gray.shape
    ys = np.linspace(0, max(0, h - 1), size, dtype=int)
    xs = np.linspace(0, max(0, w - 1), size, dtype=int)
    return gray[np.ix_(ys, xs)]


def estimate_vertical_scroll_direction(prev_img: np.ndarray, curr_img: np.ndarray) -> str:
    """
    Estimate whether page content scrolled 'down' (new content entering from bottom),
    'up' (previous content entering from top), or 'cut' (scene switch / unclear).
    """
    if prev_img.shape != curr_img.shape:
        return "cut"
    h, w, _ = prev_img.shape
    if h < 16 or w < 8:
        return "cut"

    p_gray = prev_img[:, :, 1].astype(np.float32)
    c_gray = curr_img[:, :, 1].astype(np.float32)

    # Ignore top/bottom 10% chrome bars
    y0 = max(1, h // 10)
    y1 = min(h - 1, h - y0)
    band_h = y1 - y0
    if band_h < 10:
        return "cut"

    p_band = p_gray[y0:y1, :]
    base_err = float(np.mean(np.abs(p_band - c_gray[y0:y1, :])))
    if base_err < 3.0:
        return "cut"

    best_dy = 0
    best_err = base_err
    max_shift = min(14, max(4, band_h // 3))

    for dy in range(-max_shift, max_shift + 1):
        if dy == 0:
            continue
        # Compare prev[y0:y1] against curr[y0+dy:y1+dy]
        if y0 + dy < 0 or y1 + dy > h:
            continue
        err = float(np.mean(np.abs(p_band - c_gray[y0 + dy : y1 + dy, :])))
        if err < best_err:
            best_err = err
            best_dy = dy

    # Only trust shift estimate if shifted alignment is substantially better than unshifted
    if best_dy != 0 and best_err < base_err * 0.72:
        # If curr matches prev shifted UP (dy < 0), content moved UP -> user scrolled DOWN
        # If curr matches prev shifted DOWN (dy > 0), content moved DOWN -> user scrolled UP
        return "down" if best_dy < 0 else "up"

    return "cut"


@dataclass
class FrameEvent:
    triggered: bool
    reason: str = ""
    diff_ratio: float = 0.0


class FrameAnalyzer:
    """Analyzes consecutive screen frames for short-video transitions and vibe-coding activity."""

    def __init__(self, history_limit: int = 25) -> None:
        self.prev_img: Optional[np.ndarray] = None
        self.ema_diff: float = 0.04
        self.seen_thumbs: deque[np.ndarray] = deque(maxlen=history_limit)
        self.streaming_ticks: int = 0
        self.idle_ticks: int = 0
        self.last_trigger_ts: float = 0.0

    def reset_context(self, initial_img: Optional[np.ndarray] = None) -> None:
        self.prev_img = initial_img
        self.ema_diff = 0.04
        self.streaming_ticks = 0
        self.idle_ticks = 0
        if initial_img is not None:
            self.seen_thumbs.append(make_thumbnail(initial_img))

    def _is_thumb_seen(self, thumb: np.ndarray, threshold: float = 10.5) -> bool:
        for seen in self.seen_thumbs:
            if float(np.mean(np.abs(thumb - seen))) < threshold:
                return True
        return False

    def analyze(
        self,
        curr_img: np.ndarray,
        mode: str,
        sensitivity: float = 0.24,
        vibe_on_screen_jump: bool = True,
        vibe_on_ai_finish: bool = True,
        cooldown_ms: int = 550,
        now_ts: Optional[float] = None,
    ) -> FrameEvent:
        now = time.monotonic() if now_ts is None else now_ts

        if self.prev_img is None or self.prev_img.shape != curr_img.shape:
            self.prev_img = curr_img
            self.seen_thumbs.append(make_thumbnail(curr_img))
            return FrameEvent(False)

        diff = np.abs(curr_img.astype(np.int16) - self.prev_img.astype(np.int16))
        max_ch = diff.max(axis=2)
        diff_ratio = float((max_ch > 24).mean())

        direction = estimate_vertical_scroll_direction(self.prev_img, curr_img)
        self.prev_img = curr_img

        in_cooldown = (now - self.last_trigger_ts) * 1000.0 < cooldown_ms

        if mode == "shorts":
            is_spike = diff_ratio >= sensitivity and (
                diff_ratio >= self.ema_diff * 1.45 or diff_ratio >= max(0.32, sensitivity)
            )
            # Update baseline slowly when not spiking
            if not is_spike:
                self.ema_diff = 0.85 * self.ema_diff + 0.15 * diff_ratio

            if is_spike and not in_cooldown:
                if direction == "up":
                    return FrameEvent(False, "ignored-scroll-up", diff_ratio)

                thumb = make_thumbnail(curr_img)
                if self._is_thumb_seen(thumb):
                    return FrameEvent(False, "ignored-seen-clip", diff_ratio)

                self.seen_thumbs.append(thumb)
                self.last_trigger_ts = now
                return FrameEvent(True, "shorts-frame-jump", diff_ratio)

            return FrameEvent(False, "", diff_ratio)

        if mode == "chess":
            # A chess piece move updates ~1.2%+ of the window area without requiring a full-screen jump
            if diff_ratio >= 0.012 and not in_cooldown:
                self.last_trigger_ts = now
                return FrameEvent(True, "chess-move", diff_ratio)
            return FrameEvent(False, "", diff_ratio)

        if mode == "vibe":
            # 1. Screen scroll / tab switch / large output jump
            if vibe_on_screen_jump and diff_ratio >= max(0.14, sensitivity * 0.85) and not in_cooldown:
                if direction != "up":
                    self.streaming_ticks = 0
                    self.idle_ticks = 0
                    self.last_trigger_ts = now
                    return FrameEvent(True, "vibe-screen-jump", diff_ratio)

            # 2. AI text/code streaming burst -> finished!
            if vibe_on_ai_finish:
                if 0.004 <= diff_ratio < max(0.14, sensitivity * 0.85):
                    self.streaming_ticks += 1
                    self.idle_ticks = 0
                elif diff_ratio < 0.003:
                    if self.streaming_ticks >= 3:
                        self.idle_ticks += 1
                        if self.idle_ticks >= 3 and not in_cooldown:
                            self.streaming_ticks = 0
                            self.idle_ticks = 0
                            self.last_trigger_ts = now
                            return FrameEvent(True, "vibe-ai-finish", diff_ratio)
                    else:
                        self.streaming_ticks = 0
                        self.idle_ticks = 0

            return FrameEvent(False, "", diff_ratio)

        # Fallback: watch all windows if enabled
        if mode == "other":
            is_spike = diff_ratio >= sensitivity and diff_ratio >= self.ema_diff * 1.5
            if not is_spike:
                self.ema_diff = 0.85 * self.ema_diff + 0.15 * diff_ratio
            if is_spike and not in_cooldown and direction != "up":
                self.last_trigger_ts = now
                return FrameEvent(True, "screen-jump", diff_ratio)

        return FrameEvent(False, "", diff_ratio)
