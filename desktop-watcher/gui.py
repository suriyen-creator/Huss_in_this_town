from __future__ import annotations

import time
import gi

gi.require_version("Gtk", "4.0")
from gi.repository import Gdk, GLib, Gtk, Pango  # noqa: E402

from config import WatcherSettings, load_settings  # noqa: E402
from watcher import HussDesktopWatcher, LiveStatus  # noqa: E402

CSS = b"""
window {
  background-color: #111217;
  color: #f3f4f6;
}
.title-lbl {
  font-size: 17px;
  font-weight: 800;
  color: #ffcf4d;
}
.sub-lbl {
  font-size: 11px;
  color: #9ca3af;
}
.card {
  background-color: #1b1d25;
  border: 1px solid rgba(255, 255, 255, 0.08);
  border-radius: 12px;
  padding: 10px 12px;
}
.streak-card {
  background-color: #251722;
  border: 1px solid rgba(255, 81, 47, 0.45);
  border-radius: 12px;
  padding: 10px 12px;
}
.stat-box {
  background-color: #13141a;
  border-radius: 8px;
  padding: 6px 8px;
}
.stat-num {
  font-size: 18px;
  font-weight: 900;
  color: #ffffff;
}
.stat-gold {
  font-size: 20px;
  font-weight: 900;
  color: #ffcf4d;
}
.stat-lbl {
  font-size: 10px;
  color: #9ca3af;
}
.btn-accent {
  background: linear-gradient(135deg, #ff512f, #dd2476);
  color: #ffffff;
  font-weight: 700;
  border-radius: 8px;
}
"""

I18N = {
    "both": {
        "subtitle": "จับหน้าจอคลิปสั้น & Vibe Coding / Screen & Vibe Watcher",
        "streak": "🔥 คอมโบสตรีค / HUSS Combo Streak",
        "now": "ปัจจุบัน / Now",
        "best": "สูงสุด / Best",
        "total": "ทั้งหมด / Total",
        "reset": "รีเซ็ต / Reset",
        "volume": "ระดับเสียง / Volume",
        "intro_btn": "Intro",
        "test_btn": "🔊 HUSS 1-2-3",
        "sens": "ความไวจับภาพหน้าจอ / Screen Sensitivity",
        "shorts": "จับหน้าจอคลิปสั้น / Short Videos (TikTok/IG/FB/YT)",
        "vibe": "โหมด Vibe Coding (IDE / Terminal / AI Chat)",
        "vibe_jump": "Vibe: ดังตอนเลื่อนโค้ด/เปลี่ยนหน้าจอ / Screen Jump",
        "vibe_ai": "Vibe: ดังตอน AI ตอบเสร็จ / AI Stream Finish",
        "intro_opt": "เล่นเสียงเริ่ม (In this town) / Play Intro",
        "osd_opt": "แจ้งเตือน Combo บนจอ / OSD Notification",
        "all_opt": "จับทุกหน้าต่าง / Watch All Windows",
        "dir_lbl": "โฟลเดอร์โปรเจกต์ (Vibe Save) / Watch Folder:",
    },
    "th": {
        "subtitle": "จับหน้าจอคลิปสั้นและตอน Vibe Coding",
        "streak": "🔥 คอมโบสตรีค HUSS",
        "now": "คอมโบตอนนี้",
        "best": "สถิติสูงสุด",
        "total": "HUSS ทั้งหมด",
        "reset": "รีเซ็ต",
        "volume": "ระดับเสียง",
        "intro_btn": "Intro",
        "test_btn": "🔊 ทดสอบ 1-2-3",
        "sens": "ความไวการตรวจจับหน้าจอ",
        "shorts": "จับหน้าจอคลิปสั้น (TikTok / IG / FB / YT)",
        "vibe": "โหมด Vibe Coding (IDE / Terminal / AI)",
        "vibe_jump": "Vibe: ดังตอนเลื่อนโค้ด / เปลี่ยนจอ",
        "vibe_ai": "Vibe: ดังเมื่อ AI เจนโค้ดเสร็จ",
        "intro_opt": "เล่นเสียงเริ่ม (In this town)",
        "osd_opt": "เด้งแจ้งเตือน Combo บนหน้าจอ",
        "all_opt": "จับทุกหน้าต่างบนเครื่อง",
        "dir_lbl": "โฟลเดอร์โปรเจกต์ (ดังเมื่อแก้/เซฟไฟล์):",
    },
    "en": {
        "subtitle": "Wayland Screen & Vibe-Coding Watcher",
        "streak": "🔥 HUSS Combo Streak",
        "now": "Current",
        "best": "Best",
        "total": "Total",
        "reset": "Reset",
        "volume": "Volume",
        "intro_btn": "Intro",
        "test_btn": "🔊 HUSS 1-2-3",
        "sens": "Screen Change Sensitivity",
        "shorts": "Watch Short Videos (TikTok / IG / FB / YT)",
        "vibe": "Watch Vibe Coding (IDE / Terminal / AI)",
        "vibe_jump": "Vibe: Trigger on Code Scroll / Jump",
        "vibe_ai": "Vibe: Trigger when AI Finishes Streaming",
        "intro_opt": "Play Intro (In this town) on Enter",
        "osd_opt": "Show Combo OSD Notification",
        "all_opt": "Watch All Windows (Fallback)",
        "dir_lbl": "Project Folder (Trigger on File Save):",
    },
}


class HussWatcherWindow(Gtk.ApplicationWindow):
    def __init__(self, app: Gtk.Application, watch_dir: str = "", all_windows: bool = False) -> None:
        super().__init__(application=app, title="HUSS Screen & Vibe Watcher")
        self.set_default_size(400, 620)
        self.set_resizable(False)

        self.settings: WatcherSettings = load_settings()
        if watch_dir:
            self.settings.watch_dir = watch_dir
        if all_windows:
            self.settings.watch_all_windows = True

        self._i18n_widgets: list[tuple[Gtk.Widget, str]] = []
        self._lang_buttons: dict[str, Gtk.Button] = {}

        self.watcher = HussDesktopWatcher(settings=self.settings, on_update=self._on_watcher_update)
        self._build_ui()
        self._apply_i18n(self.settings.language)
        self._sync_ui_from_settings()

        self.watcher.start_background()
        self.connect("close-request", self._on_close)

    def _reg_i18n(self, widget: Gtk.Widget, key: str) -> Gtk.Widget:
        self._i18n_widgets.append((widget, key))
        return widget

    def _build_ui(self) -> None:
        root = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10)
        root.set_margin_top(14)
        root.set_margin_bottom(14)
        root.set_margin_start(14)
        root.set_margin_end(14)
        self.set_child(root)

        # Header
        header = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        title_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2)
        title_box.set_hexpand(True)
        t_lbl = Gtk.Label(label="HUSS Screen & Vibe", xalign=0)
        t_lbl.add_css_class("title-lbl")
        s_lbl = Gtk.Label(xalign=0)
        s_lbl.add_css_class("sub-lbl")
        self._reg_i18n(s_lbl, "subtitle")
        title_box.append(t_lbl)
        title_box.append(s_lbl)
        header.append(title_box)

        # Language pills
        lang_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=2)
        for code, label in [("both", "TH/EN"), ("th", "ไทย"), ("en", "EN")]:
            btn = Gtk.Button(label=label)
            btn.connect("clicked", lambda _b, c=code: self._set_language(c))
            lang_box.append(btn)
            self._lang_buttons[code] = btn
        header.append(lang_box)

        self.enabled_switch = Gtk.Switch()
        self.enabled_switch.set_valign(Gtk.Align.CENTER)
        self.enabled_switch.connect("state-set", self._on_enabled_toggled)
        header.append(self.enabled_switch)
        root.append(header)

        # Live Status Card
        status_card = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
        status_card.add_css_class("card")
        self.mode_lbl = Gtk.Label(label="Mode: Initializing...", xalign=0)
        self.win_lbl = Gtk.Label(label="Window: -", xalign=0)
        self.win_lbl.set_ellipsize(Pango.EllipsizeMode.END)
        self.win_lbl.add_css_class("sub-lbl")
        self.event_lbl = Gtk.Label(label="Ready", xalign=0)
        self.event_lbl.add_css_class("sub-lbl")
        status_card.append(self.mode_lbl)
        status_card.append(self.win_lbl)
        status_card.append(self.event_lbl)
        root.append(status_card)

        # Combo Streak Card
        streak_card = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        streak_card.add_css_class("streak-card")
        st_head = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        st_title = Gtk.Label(xalign=0)
        st_title.set_hexpand(True)
        self._reg_i18n(st_title, "streak")
        reset_btn = Gtk.Button()
        self._reg_i18n(reset_btn, "reset")
        reset_btn.connect("clicked", lambda _b: self.watcher.reset_stats())
        st_head.append(st_title)
        st_head.append(reset_btn)
        streak_card.append(st_head)

        grid = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8, homogeneous=True)
        self.now_val, now_box = self._make_stat_box("now", gold=True)
        self.best_val, best_box = self._make_stat_box("best")
        self.total_val, total_box = self._make_stat_box("total")
        grid.append(now_box)
        grid.append(best_box)
        grid.append(total_box)
        streak_card.append(grid)
        root.append(streak_card)

        # Volume & Test Buttons
        vol_card = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
        vol_card.add_css_class("card")
        vol_top = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        v_lbl = Gtk.Label(xalign=0)
        v_lbl.set_hexpand(True)
        self._reg_i18n(v_lbl, "volume")
        self.vol_pct_lbl = Gtk.Label(label="85%")
        vol_top.append(v_lbl)
        vol_top.append(self.vol_pct_lbl)
        vol_card.append(vol_top)

        vol_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        self.vol_scale = Gtk.Scale.new_with_range(Gtk.Orientation.HORIZONTAL, 0, 100, 1)
        self.vol_scale.set_hexpand(True)
        self.vol_scale.connect("value-changed", self._on_volume_changed)
        intro_btn = Gtk.Button()
        self._reg_i18n(intro_btn, "intro_btn")
        intro_btn.connect("clicked", lambda _b: self.watcher.audio.play_intro(volume=self.settings.volume))
        test_btn = Gtk.Button()
        test_btn.add_css_class("btn-accent")
        self._reg_i18n(test_btn, "test_btn")
        test_btn.connect("clicked", lambda _b: self.watcher.audio.play_next_huss(volume=self.settings.volume, cooldown_ms=0))
        vol_row.append(self.vol_scale)
        vol_row.append(intro_btn)
        vol_row.append(test_btn)
        vol_card.append(vol_row)

        # Sensitivity
        sens_top = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        sens_lbl = Gtk.Label(xalign=0)
        sens_lbl.set_hexpand(True)
        self._reg_i18n(sens_lbl, "sens")
        self.sens_val_lbl = Gtk.Label(label="24%")
        sens_top.append(sens_lbl)
        sens_top.append(self.sens_val_lbl)
        vol_card.append(sens_top)

        self.sens_scale = Gtk.Scale.new_with_range(Gtk.Orientation.HORIZONTAL, 10, 45, 1)
        self.sens_scale.connect("value-changed", self._on_sens_changed)
        vol_card.append(self.sens_scale)
        root.append(vol_card)

        # Options Checkboxes
        opts_card = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
        opts_card.add_css_class("card")

        self.chk_shorts = self._make_check("shorts", self._on_opt_changed)
        self.chk_vibe = self._make_check("vibe", self._on_opt_changed)
        self.chk_vibe_jump = self._make_check("vibe_jump", self._on_opt_changed)
        self.chk_vibe_ai = self._make_check("vibe_ai", self._on_opt_changed)
        self.chk_intro = self._make_check("intro_opt", self._on_opt_changed)
        self.chk_osd = self._make_check("osd_opt", self._on_opt_changed)
        self.chk_all = self._make_check("all_opt", self._on_opt_changed)

        for chk in (
            self.chk_shorts,
            self.chk_vibe,
            self.chk_vibe_jump,
            self.chk_vibe_ai,
            self.chk_intro,
            self.chk_osd,
            self.chk_all,
        ):
            opts_card.append(chk)

        dir_lbl = Gtk.Label(xalign=0)
        dir_lbl.add_css_class("sub-lbl")
        dir_lbl.set_margin_top(6)
        self._reg_i18n(dir_lbl, "dir_lbl")
        opts_card.append(dir_lbl)

        dir_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        self.dir_entry = Gtk.Entry()
        self.dir_entry.set_hexpand(True)
        self.dir_entry.set_placeholder_text("/home/bestz/Projects/...")
        apply_dir_btn = Gtk.Button(label="Set")
        apply_dir_btn.connect("clicked", lambda _b: self._on_opt_changed())
        dir_row.append(self.dir_entry)
        dir_row.append(apply_dir_btn)
        opts_card.append(dir_row)

        root.append(opts_card)

    def _make_stat_box(self, i18n_key: str, gold: bool = False) -> tuple[Gtk.Label, Gtk.Box]:
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2)
        box.add_css_class("stat-box")
        val = Gtk.Label(label="0")
        val.add_css_class("stat-gold" if gold else "stat-num")
        lbl = Gtk.Label()
        lbl.add_css_class("stat-lbl")
        self._reg_i18n(lbl, i18n_key)
        box.append(val)
        box.append(lbl)
        return val, box

    def _make_check(self, i18n_key: str, cb) -> Gtk.CheckButton:
        chk = Gtk.CheckButton()
        chk.connect("toggled", lambda _w: cb())
        self._reg_i18n(chk, i18n_key)
        return chk

    def _apply_i18n(self, lang: str) -> None:
        d = I18N.get(lang, I18N["both"])
        for widget, key in self._i18n_widgets:
            if key in d:
                widget.set_label(d[key])
        for code, btn in self._lang_buttons.items():
            if code == lang:
                btn.add_css_class("btn-accent")
            else:
                btn.remove_css_class("btn-accent")

    def _set_language(self, lang: str) -> None:
        self.settings.language = lang
        self._apply_i18n(lang)
        self.watcher.update_settings(self.settings)

    def _sync_ui_from_settings(self) -> None:
        self._syncing = True
        self.enabled_switch.set_active(self.settings.enabled)
        self.vol_scale.set_value(round(self.settings.volume * 100))
        self.vol_pct_lbl.set_text(f"{round(self.settings.volume * 100)}%")
        self.sens_scale.set_value(round(self.settings.sensitivity * 100))
        self.sens_val_lbl.set_text(f"{round(self.settings.sensitivity * 100)}%")
        self.chk_shorts.set_active(self.settings.watch_shorts)
        self.chk_vibe.set_active(self.settings.watch_vibe_coding)
        self.chk_vibe_jump.set_active(self.settings.vibe_on_screen_jump)
        self.chk_vibe_ai.set_active(self.settings.vibe_on_ai_finish)
        self.chk_intro.set_active(self.settings.play_intro)
        self.chk_osd.set_active(self.settings.show_osd_notification)
        self.chk_all.set_active(self.settings.watch_all_windows)
        self.dir_entry.set_text(self.settings.watch_dir)
        self._syncing = False

    def _on_enabled_toggled(self, _sw, state: bool) -> bool:
        if getattr(self, "_syncing", False):
            return False
        self.settings.enabled = bool(state)
        self.watcher.update_settings(self.settings)
        return False

    def _on_volume_changed(self, scale: Gtk.Scale) -> None:
        if getattr(self, "_syncing", False):
            return
        pct = int(round(scale.get_value()))
        self.vol_pct_lbl.set_text(f"{pct}%")
        self.settings.volume = pct / 100.0
        self.watcher.update_settings(self.settings)

    def _on_sens_changed(self, scale: Gtk.Scale) -> None:
        if getattr(self, "_syncing", False):
            return
        pct = int(round(scale.get_value()))
        self.sens_val_lbl.set_text(f"{pct}%")
        self.settings.sensitivity = pct / 100.0
        self.watcher.update_settings(self.settings)

    def _on_opt_changed(self) -> None:
        if getattr(self, "_syncing", False):
            return
        self.settings.watch_shorts = self.chk_shorts.get_active()
        self.settings.watch_vibe_coding = self.chk_vibe.get_active()
        self.settings.vibe_on_screen_jump = self.chk_vibe_jump.get_active()
        self.settings.vibe_on_ai_finish = self.chk_vibe_ai.get_active()
        self.settings.play_intro = self.chk_intro.get_active()
        self.settings.show_osd_notification = self.chk_osd.get_active()
        self.settings.watch_all_windows = self.chk_all.get_active()
        self.settings.watch_dir = self.dir_entry.get_text().strip()
        self.watcher.update_settings(self.settings)

    def _on_watcher_update(self, status: LiveStatus) -> None:
        GLib.idle_add(self._apply_live_status, status)

    def _apply_live_status(self, st: LiveStatus) -> bool:
        badge = {
            "shorts": "🎬 Short Video",
            "vibe": "💻 Vibe Coding",
            "other": "🖥️ Screen",
            "paused": "⏸️ Paused",
            "idle": "💤 Idle",
        }.get(st.category, st.category)

        self.mode_lbl.set_text(f"{badge} ({st.app_label})")
        self.win_lbl.set_text(f"Window: {st.window_title}")
        self.event_lbl.set_text(f"Last: {st.last_event}")

        active_streak = (
            st.stats.current_streak
            if st.stats.last_huss_ts > 0
            and (time.time() - st.stats.last_huss_ts) <= self.settings.streak_timeout_sec
            else 0
        )
        self.now_val.set_text(f"x{active_streak}")
        self.best_val.set_text(f"x{st.stats.best_streak}")
        self.total_val.set_text(f"{st.stats.total_count}")
        return False

    def _on_close(self, _win) -> bool:
        self.watcher.stop()
        return False


def launch_gui(watch_dir: str = "", all_windows: bool = False) -> int:
    app = Gtk.Application(application_id="com.huss.watcher")

    def on_activate(gtk_app: Gtk.Application) -> None:
        provider = Gtk.CssProvider()
        provider.load_from_data(CSS)
        display = Gdk.Display.get_default()
        if display:
            Gtk.StyleContext.add_provider_for_display(
                display, provider, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION
            )
        win = HussWatcherWindow(gtk_app, watch_dir=watch_dir, all_windows=all_windows)
        win.present()

    app.connect("activate", on_activate)
    return app.run(None)
