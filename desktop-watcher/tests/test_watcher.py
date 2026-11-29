import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from config import compute_next_stats, resolve_sound_paths, WatcherStats  # noqa: E402
from screen_capture import FrameAnalyzer, parse_ppm  # noqa: E402
from window_detector import classify_window  # noqa: E402
from workspace_watcher import WorkspaceFileWatcher  # noqa: E402


class TestDesktopWatcher(unittest.TestCase):
    def test_sound_paths_exist(self):
        paths = resolve_sound_paths()
        for key in ("intro", "huss1", "huss2", "huss3"):
            self.assertTrue(paths[key].exists(), f"Missing sound file: {paths[key]}")

    def test_classify_window_shorts_and_vibe(self):
        self.assertEqual(classify_window("brave-browser", "TikTok - Make Your Day"), ("shorts", "tiktok"))
        self.assertEqual(classify_window("firefox", "Funny cat #shorts - YouTube"), ("shorts", "youtube"))
        self.assertEqual(classify_window("brave-browser", "Instagram Reels"), ("shorts", "instagram"))
        self.assertEqual(classify_window("firefox", "Watch Facebook Reels"), ("shorts", "facebook"))
        self.assertEqual(classify_window("scrcpy", "SM-S918B"), ("shorts", "scrcpy"))
        self.assertEqual(classify_window("brave-browser", "Play Chess Online - Chess.com"), ("chess", "chess.com"))

        self.assertEqual(classify_window("Code", "main.py - Huss_ext - Visual Studio Code")[0], "vibe")
        self.assertEqual(classify_window("Code.exe", "app.py - Visual Studio Code"), ("vibe", "code"))
        self.assertEqual(classify_window("Cursor.exe", "index.ts"), ("vibe", "cursor"))
        self.assertEqual(classify_window("WindowsTerminal.exe", "PowerShell"), ("vibe", "windowsterminal"))
        self.assertEqual(classify_window("brave.exe", "TikTok - Brave"), ("shorts", "tiktok"))
        self.assertEqual(classify_window("scrcpy.exe", "Pixel 8"), ("shorts", "scrcpy"))
        self.assertEqual(classify_window("cursor", "app.tsx"), ("vibe", "cursor"))
        self.assertEqual(classify_window("kitty", "claude code"), ("vibe", "kitty"))
        self.assertEqual(classify_window("brave-browser", "Claude - Anthropic")[0], "vibe")
        self.assertEqual(classify_window("brave-browser", "how to code in python - Google Search")[0], "other")

    def test_parse_ppm_with_comment(self):
        w, h = 24, 24
        rgb = np.full((h, w, 3), 120, dtype=np.uint8)
        raw = f"P6\n# test comment\n{w} {h}\n255\n".encode("ascii") + rgb.tobytes()
        parsed = parse_ppm(raw, stride=4)
        self.assertIsNotNone(parsed)
        self.assertEqual(parsed.shape, (6, 6, 3))
        self.assertEqual(int(parsed[0, 0, 0]), 120)

    def test_shorts_frame_analyzer_seen_and_scroll_up(self):
        analyzer = FrameAnalyzer()
        rng = np.random.default_rng(42)

        # Clip 1
        clip1 = rng.integers(10, 60, size=(48, 48, 3), dtype=np.uint8)
        evt0 = analyzer.analyze(clip1, mode="shorts", now_ts=1.0)
        self.assertFalse(evt0.triggered)

        # Minor playback motion on Clip 1 -> should NOT trigger
        clip1_next = np.clip(clip1.astype(np.int16) + 5, 0, 255).astype(np.uint8)
        evt_play = analyzer.analyze(clip1_next, mode="shorts", now_ts=1.3)
        self.assertFalse(evt_play.triggered)

        # Switch to Clip 2 -> SHOULD trigger
        clip2 = rng.integers(180, 250, size=(48, 48, 3), dtype=np.uint8)
        evt2 = analyzer.analyze(clip2, mode="shorts", now_ts=2.5)
        self.assertTrue(evt2.triggered)
        self.assertEqual(evt2.reason, "shorts-frame-jump")

        # Return to Clip 1 (previously seen!) -> MUST be ignored
        evt_back = analyzer.analyze(clip1, mode="shorts", now_ts=4.0)
        self.assertFalse(evt_back.triggered)
        self.assertEqual(evt_back.reason, "ignored-seen-clip")

    def test_shorts_vertical_scroll_up_ignored(self):
        analyzer = FrameAnalyzer()
        # Create horizontally striped image with unique row pattern
        y = np.linspace(0, 255, 60, dtype=np.uint8)[:, None, None]
        base = np.repeat(np.repeat(y, 40, axis=1), 3, axis=2)
        # Add strong vertical gradient features
        base[10:20, :, :] = 250
        base[30:40, :, :] = 15

        analyzer.analyze(base, mode="shorts", now_ts=1.0)
        # Simulate user scrolling UP -> image content shifts DOWN (+5 rows)
        scrolled_up = np.roll(base, shift=5, axis=0)
        scrolled_up[:5, :, :] = 200
        evt = analyzer.analyze(scrolled_up, mode="shorts", sensitivity=0.10, now_ts=2.0)
        self.assertFalse(evt.triggered)
        self.assertEqual(evt.reason, "ignored-scroll-up")

    def test_vibe_ai_finish_detection(self):
        analyzer = FrameAnalyzer()
        base = np.zeros((40, 40, 3), dtype=np.uint8)
        analyzer.analyze(base, mode="vibe", now_ts=1.0)

        # Simulate 4 ticks of small AI streaming text changes
        curr = base.copy()
        for i in range(4):
            curr[i * 2 : i * 2 + 2, :20, :] = 220
            evt = analyzer.analyze(curr.copy(), mode="vibe", now_ts=1.2 + i * 0.25)
            self.assertFalse(evt.triggered)

        # Simulate 3 quiet ticks after streaming stops -> triggers vibe-ai-finish!
        triggered = []
        for j in range(3):
            evt = analyzer.analyze(curr.copy(), mode="vibe", now_ts=2.5 + j * 0.25)
            if evt.triggered:
                triggered.append(evt.reason)
        self.assertEqual(triggered, ["vibe-ai-finish"])

    def test_workspace_file_watcher(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "app.py"
            p.write_text("print(1)\n", encoding="utf-8")
            watcher = WorkspaceFileWatcher(tmp, debounce_sec=1.0)
            self.assertIsNone(watcher.poll_changed(now_ts=1.0))

            p.write_text("print(2)\n", encoding="utf-8")
            # Ensure mtime advances reliably
            import os
            os.utime(p, (2000000000, 2000000000))
            self.assertEqual(watcher.poll_changed(now_ts=3.0), "app.py")
            # Debounced within 1s
            os.utime(p, (2000000005, 2000000005))
            self.assertIsNone(watcher.poll_changed(now_ts=3.2))

    def test_compute_next_stats(self):
        st = WatcherStats()
        st = compute_next_stats(st, "shorts", now_ts=100.0, streak_timeout_sec=10)
        self.assertEqual((st.current_streak, st.shorts_count, st.vibe_count), (1, 1, 0))
        st = compute_next_stats(st, "vibe", now_ts=105.0, streak_timeout_sec=10)
        self.assertEqual((st.current_streak, st.shorts_count, st.vibe_count), (2, 1, 1))
        st = compute_next_stats(st, "vibe", now_ts=130.0, streak_timeout_sec=10)
        self.assertEqual((st.current_streak, st.best_streak, st.total_count), (1, 2, 3))

    def test_chess_frame_analyzer(self):
        analyzer = FrameAnalyzer()
        board = np.zeros((40, 40, 3), dtype=np.uint8)
        analyzer.analyze(board, mode="chess", now_ts=1.0)

        # Tiny cursor jitter -> ignored
        tiny = board.copy()
        tiny[0, 0, :] = 200
        self.assertFalse(analyzer.analyze(tiny, mode="chess", now_ts=1.3).triggered)

        # Piece move changing ~4% of board -> triggers chess-move
        moved = tiny.copy()
        moved[8:16, 8:16, :] = 240
        evt = analyzer.analyze(moved, mode="chess", now_ts=2.0)
        self.assertTrue(evt.triggered)
        self.assertEqual(evt.reason, "chess-move")


if __name__ == "__main__":
    unittest.main()
