from __future__ import annotations

import argparse
import sys
import threading
import time
from dataclasses import dataclass
from typing import Callable, Optional

from audio import DesktopAudioPlayer
from combo import show_combo_notification
from config import (
    WatcherSettings,
    WatcherStats,
    compute_next_stats,
    load_settings,
    load_stats,
    save_settings,
    save_stats,
)
from screen_capture import FrameAnalyzer, capture_frame
from window_detector import classify_window, get_active_window
from workspace_watcher import WorkspaceFileWatcher


@dataclass
class LiveStatus:
    running: bool
    category: str
    app_label: str
    window_title: str
    last_event: str
    stats: WatcherStats


class HussDesktopWatcher:
    def __init__(
        self,
        settings: Optional[WatcherSettings] = None,
        on_update: Optional[Callable[[LiveStatus], None]] = None,
    ) -> None:
        self.settings = settings or load_settings()
        self.stats = load_stats()
        self.on_update = on_update

        self.audio = DesktopAudioPlayer()
        self.analyzer = FrameAnalyzer()
        self.file_watcher = WorkspaceFileWatcher(self.settings.watch_dir)

        self._stop_event = threading.Event()
        self._thread: Optional[threading.Thread] = None
        self._lock = threading.Lock()

        self._prev_mode_key: Optional[str] = None
        self._last_intro_ts: float = 0.0
        self._last_event_text: str = "Ready / พร้อมทำงาน"

    def update_settings(self, new_settings: WatcherSettings) -> None:
        with self._lock:
            self.settings = new_settings
            self.file_watcher.set_dir(new_settings.watch_dir)
            save_settings(new_settings)

    def reset_stats(self) -> None:
        with self._lock:
            self.stats = WatcherStats()
            save_stats(self.stats)
            self._emit_status("idle", "-", "-", "Stats reset / รีเซ็ตสถิติแล้ว")

    def _emit_status(self, category: str, app_label: str, title: str, event_text: str) -> None:
        if not self.on_update:
            return
        self.on_update(
            LiveStatus(
                running=not self._stop_event.is_set(),
                category=category,
                app_label=app_label,
                window_title=title,
                last_event=event_text,
                stats=self.stats,
            )
        )

    def _is_category_enabled(self, category: str, cfg: WatcherSettings) -> bool:
        if not cfg.enabled:
            return False
        if category == "shorts":
            return cfg.watch_shorts
        if category == "vibe":
            return cfg.watch_vibe_coding
        if category == "chess":
            return cfg.watch_chess
        return cfg.watch_all_windows

    def _trigger_huss(self, category: str, reason: str, cfg: WatcherSettings) -> None:
        played, key = self.audio.play_next_huss(
            volume=cfg.volume,
            overlap=cfg.overlap_audio,
            cooldown_ms=cfg.cooldown_ms,
        )
        if not played:
            return

        self.stats = compute_next_stats(
            self.stats,
            category=category,
            streak_timeout_sec=cfg.streak_timeout_sec,
        )
        save_stats(self.stats)

        self._last_event_text = f"{key.upper()} ({reason}) • x{self.stats.current_streak}"
        if cfg.show_osd_notification:
            show_combo_notification(
                self.stats,
                category=category,
                reason=reason,
                language=cfg.language,
            )

    def step_once(self) -> None:
        with self._lock:
            cfg = self.settings

        if not cfg.enabled:
            self._emit_status("paused", "-", "-", "Paused / หยุดชั่วคราว")
            return

        win = get_active_window()
        if win is not None:
            category, app_label = classify_window(win.win_class, win.win_title)
            title = win.win_title
        else:
            category = "other"
            app_label = "fullscreen"
            title = "Full Screen"

        if not self._is_category_enabled(category, cfg):
            self._prev_mode_key = None
            self._emit_status("idle", app_label, title, self._last_event_text)
            return

        mode_key = f"{category}:{app_label}"
        now = time.monotonic()

        # Entering a new active feed or vibe-coding context
        if mode_key != self._prev_mode_key:
            self._prev_mode_key = mode_key
            initial_frame = capture_frame(win_info=win)
            self.analyzer.reset_context(initial_frame)
            if cfg.play_intro and (now - self._last_intro_ts) >= 6.0:
                self.audio.reset_sequence()
                if self.audio.play_intro(volume=cfg.volume, overlap=cfg.overlap_audio):
                    self._last_intro_ts = now
                    self._last_event_text = f"Intro (in_this_town) • {app_label}"
            self._emit_status(category, app_label, title, self._last_event_text)
            return

        # 1. Screen frame check
        frame = capture_frame(win_info=win)
        if frame is not None:
            evt = self.analyzer.analyze(
                frame,
                mode=category,
                sensitivity=cfg.sensitivity,
                vibe_on_screen_jump=cfg.vibe_on_screen_jump,
                vibe_on_ai_finish=cfg.vibe_on_ai_finish,
                cooldown_ms=cfg.cooldown_ms,
                now_ts=now,
            )
            if evt.triggered:
                self._trigger_huss(category, evt.reason, cfg)
            elif evt.reason in ("ignored-scroll-up", "ignored-seen-clip"):
                self._last_event_text = f"Skipped ({evt.reason})"

        # 2. Optional workspace file-save watcher during vibe coding
        if category == "vibe" and cfg.vibe_on_file_save and cfg.watch_dir:
            changed = self.file_watcher.poll_changed(now_ts=now)
            if changed:
                self._trigger_huss("vibe", f"saved:{changed}", cfg)

        self._emit_status(category, app_label, title, self._last_event_text)

    def start_background(self) -> None:
        if self._thread and self._thread.is_alive():
            return
        self._stop_event.clear()
        self._thread = threading.Thread(target=self._run_loop, daemon=True)
        self._thread.start()

    def stop(self) -> None:
        self._stop_event.set()
        if self._thread:
            self._thread.join(timeout=1.5)
        self.audio.stop_current()

    def _run_loop(self) -> None:
        while not self._stop_event.is_set():
            start_t = time.monotonic()
            try:
                self.step_once()
            except Exception as err:
                self._last_event_text = f"Error: {err}"
            interval = max(0.12, self.settings.poll_interval_ms / 1000.0)
            elapsed = time.monotonic() - start_t
            sleep_for = max(0.05, interval - elapsed)
            self._stop_event.wait(sleep_for)


def run_cli(args: argparse.Namespace) -> int:
    settings = load_settings()
    if args.watch_dir:
        settings.watch_dir = args.watch_dir
    if args.all_windows:
        settings.watch_all_windows = True

    def on_update(st: LiveStatus) -> None:
        if args.verbose:
            print(
                f"[{st.category}:{st.app_label}] streak=x{st.stats.current_streak} "
                f"best=x{st.stats.best_streak} total={st.stats.total_count} | {st.last_event}",
                flush=True,
            )

    watcher = HussDesktopWatcher(settings=settings, on_update=on_update)
    print("🔥 HUSS Desktop Watcher (CLI) started. Press Ctrl+C to stop.")
    print(f"   Audio backend: {watcher.audio.backend or 'NONE (install ffplay/mpv)'}")
    if settings.watch_dir:
        print(f"   Watching code dir: {settings.watch_dir}")

    try:
        while True:
            watcher.step_once()
            time.sleep(max(0.12, watcher.settings.poll_interval_ms / 1000.0))
    except KeyboardInterrupt:
        watcher.stop()
        print("\nStopped.")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="HUSS Desktop Screen & Vibe-Coding Watcher")
    parser.add_argument("--cli", action="store_true", help="Run headless in terminal (no GTK window)")
    parser.add_argument("--watch-dir", type=str, default="", help="Optional project folder to watch during vibe coding")
    parser.add_argument("--all-windows", action="store_true", help="Also watch non-browser/non-IDE windows")
    parser.add_argument("--verbose", "-v", action="store_true", help="Print live detection ticks in CLI mode")
    args = parser.parse_args()

    if args.cli:
        return run_cli(args)

    if sys.platform != "win32":
        try:
            from gui import launch_gui
            return launch_gui(watch_dir=args.watch_dir, all_windows=args.all_windows)
        except Exception:
            pass

    try:
        from gui_tk import launch_tk_gui
        return launch_tk_gui(watch_dir=args.watch_dir, all_windows=args.all_windows)
    except Exception as err:
        print(f"[HUSS] GUI unavailable ({err}), falling back to CLI mode...", file=sys.stderr)
        return run_cli(args)


if __name__ == "__main__":
    raise SystemExit(main())
