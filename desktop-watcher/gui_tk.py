from __future__ import annotations

import queue
import time
import tkinter as tk
from tkinter import ttk
from typing import Optional

from combo import set_osd_callback
from config import WatcherSettings, load_settings
from watcher import HussDesktopWatcher, LiveStatus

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
        "sens": "ความไวจับหน้าจอ / Sensitivity",
        "shorts": "จับหน้าจอคลิปสั้น (TikTok/IG/FB/YT)",
        "vibe": "โหมด Vibe Coding (IDE/Terminal/AI)",
        "vibe_jump": "Vibe: ดังตอนเลื่อนโค้ด / Screen Jump",
        "vibe_ai": "Vibe: ดังตอน AI ตอบเสร็จ / AI Finish",
        "intro_opt": "เล่นเสียงเริ่ม (In this town)",
        "osd_opt": "แจ้งเตือน Combo บนจอ / OSD",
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
        "subtitle": "Screen & Vibe-Coding Watcher",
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
        "osd_opt": "Show Combo OSD Popup",
        "all_opt": "Watch All Windows (Fallback)",
        "dir_lbl": "Project Folder (Trigger on File Save):",
    },
}


class TkComboOsd:
    """Floating top-right Combo HUD toast + 0.5s center HUSS! pop for Windows / Tkinter."""

    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        self.win: Optional[tk.Toplevel] = None
        self.title_lbl: Optional[tk.Label] = None
        self.body_lbl: Optional[tk.Label] = None
        self.hide_after_id: Optional[str] = None
        self.center_win: Optional[tk.Toplevel] = None
        self.center_hide_id: Optional[str] = None

    def show_center_pop(self) -> None:
        if self.center_win is None or not self.center_win.winfo_exists():
            cwin = tk.Toplevel(self.root)
            cwin.overrideredirect(True)
            cwin.attributes("-topmost", True)
            trans_bg = "#010101"
            cwin.configure(bg=trans_bg)
            try:
                cwin.attributes("-transparentcolor", trans_bg)
                cwin.attributes("-disabled", True)
            except Exception:
                pass
            tk.Label(
                cwin,
                text="HUSS!",
                fg="#ffcf4d",
                bg=trans_bg,
                font=("Impact", 72, "bold"),
                padx=20,
                pady=8,
            ).pack()
            self.center_win = cwin
        else:
            self.center_win.deiconify()

        self.center_win.update_idletasks()
        sw = self.root.winfo_screenwidth()
        sh = self.root.winfo_screenheight()
        w = self.center_win.winfo_reqwidth()
        h = self.center_win.winfo_reqheight()
        x = max(0, (sw - w) // 2)
        y = max(0, (sh - h) // 2)
        self.center_win.geometry(f"+{x}+{y}")

        if self.center_hide_id:
            self.root.after_cancel(self.center_hide_id)
        self.center_hide_id = self.root.after(500, self.hide_center)

    def hide_center(self) -> None:
        if self.center_win is not None and self.center_win.winfo_exists():
            self.center_win.withdraw()

    def show(self, title: str, body: str) -> None:
        self.show_center_pop()
        if self.win is None or not self.win.winfo_exists():
            win = tk.Toplevel(self.root)
            win.overrideredirect(True)
            win.attributes("-topmost", True)
            win.configure(bg="#251722", highlightthickness=2, highlightbackground="#ff512f")
            self.title_lbl = tk.Label(
                win,
                text=title,
                fg="#ffcf4d",
                bg="#251722",
                font=("Segoe UI", 13, "bold"),
                padx=14,
                pady=4,
            )
            self.title_lbl.pack(anchor="w")
            self.body_lbl = tk.Label(
                win,
                text=body,
                fg="#f3f4f6",
                bg="#251722",
                font=("Segoe UI", 9),
                padx=14,
                pady=4,
            )
            self.body_lbl.pack(anchor="w")
            self.win = win
        else:
            if self.title_lbl:
                self.title_lbl.configure(text=title)
            if self.body_lbl:
                self.body_lbl.configure(text=body)
            self.win.deiconify()

        self.win.update_idletasks()
        sw = self.root.winfo_screenwidth()
        w = self.win.winfo_reqwidth()
        x = max(10, sw - w - 24)
        self.win.geometry(f"+{x}+48")

        if self.hide_after_id:
            self.root.after_cancel(self.hide_after_id)
        self.hide_after_id = self.root.after(2300, self.hide)

    def hide(self) -> None:
        if self.win is not None and self.win.winfo_exists():
            self.win.withdraw()


class HussTkApp:
    def __init__(self, watch_dir: str = "", all_windows: bool = False) -> None:
        self.root = tk.Tk()
        self.root.title("HUSS Screen & Vibe Watcher")
        self.root.configure(bg="#111217")
        self.root.geometry("410x660")
        self.root.resizable(False, False)

        self.settings: WatcherSettings = load_settings()
        if watch_dir:
            self.settings.watch_dir = watch_dir
        if all_windows:
            self.settings.watch_all_windows = True

        self._ui_queue: queue.Queue = queue.Queue()
        self._osd = TkComboOsd(self.root)
        set_osd_callback(lambda t, b: self._ui_queue.put(("osd", t, b)))

        self.watcher = HussDesktopWatcher(
            settings=self.settings,
            on_update=lambda st: self._ui_queue.put(("status", st)),
        )

        self._i18n_map: list[tuple[tk.Widget, str]] = []
        self._lang_btns: dict[str, tk.Button] = {}
        self._build_ui()
        self._apply_i18n(self.settings.language)

        self.watcher.start_background()
        self.root.protocol("WM_DELETE_WINDOW", self._on_close)
        self.root.after(80, self._drain_queue)

    def _reg(self, widget: tk.Widget, key: str) -> tk.Widget:
        self._i18n_map.append((widget, key))
        return widget

    def _build_ui(self) -> None:
        bg = "#111217"
        card_bg = "#1b1d25"
        fg = "#f3f4f6"
        muted = "#9ca3af"

        main = tk.Frame(self.root, bg=bg, padx=14, pady=12)
        main.pack(fill="both", expand=True)

        # Header
        hdr = tk.Frame(main, bg=bg)
        hdr.pack(fill="x", pady=(0, 8))

        left = tk.Frame(hdr, bg=bg)
        left.pack(side="left", fill="x", expand=True)
        tk.Label(left, text="HUSS Screen & Vibe", fg="#ffcf4d", bg=bg, font=("Segoe UI", 14, "bold")).pack(anchor="w")
        sub = tk.Label(left, text="", fg=muted, bg=bg, font=("Segoe UI", 9))
        sub.pack(anchor="w")
        self._reg(sub, "subtitle")

        right = tk.Frame(hdr, bg=bg)
        right.pack(side="right")
        for code, lbl in [("both", "TH/EN"), ("th", "ไทย"), ("en", "EN")]:
            b = tk.Button(
                right,
                text=lbl,
                font=("Segoe UI", 8, "bold"),
                bd=0,
                padx=6,
                pady=3,
                command=lambda c=code: self._set_lang(c),
            )
            b.pack(side="left", padx=1)
            self._lang_btns[code] = b

        self.var_enabled = tk.BooleanVar(value=self.settings.enabled)
        tk.Checkbutton(
            right,
            text="ON",
            variable=self.var_enabled,
            fg="#ffcf4d",
            bg=bg,
            selectcolor="#251722",
            activebackground=bg,
            font=("Segoe UI", 9, "bold"),
            command=self._save_opts,
        ).pack(side="left", padx=(6, 0))

        # Status card
        st_card = tk.Frame(main, bg=card_bg, padx=10, pady=8, highlightthickness=1, highlightbackground="#2a2d3a")
        st_card.pack(fill="x", pady=(0, 8))
        self.lbl_mode = tk.Label(st_card, text="Mode: -", fg=fg, bg=card_bg, font=("Segoe UI", 10, "bold"), anchor="w")
        self.lbl_mode.pack(fill="x")
        self.lbl_win = tk.Label(st_card, text="Window: -", fg=muted, bg=card_bg, font=("Segoe UI", 9), anchor="w")
        self.lbl_win.pack(fill="x")
        self.lbl_evt = tk.Label(st_card, text="Ready", fg=muted, bg=card_bg, font=("Segoe UI", 9), anchor="w")
        self.lbl_evt.pack(fill="x")

        # Combo card
        cmb_card = tk.Frame(main, bg="#251722", padx=10, pady=8, highlightthickness=1, highlightbackground="#ff512f")
        cmb_card.pack(fill="x", pady=(0, 8))
        cmb_top = tk.Frame(cmb_card, bg="#251722")
        cmb_top.pack(fill="x", pady=(0, 6))
        st_title = tk.Label(cmb_top, text="", fg="#ffcf4d", bg="#251722", font=("Segoe UI", 10, "bold"))
        st_title.pack(side="left")
        self._reg(st_title, "streak")
        rst_btn = tk.Button(
            cmb_top,
            text="",
            fg=muted,
            bg="#1b1d25",
            bd=0,
            padx=8,
            pady=2,
            font=("Segoe UI", 8),
            command=self.watcher.reset_stats,
        )
        rst_btn.pack(side="right")
        self._reg(rst_btn, "reset")

        grid = tk.Frame(cmb_card, bg="#251722")
        grid.pack(fill="x")
        self.val_now = self._make_stat(grid, 0, "now", gold=True)
        self.val_best = self._make_stat(grid, 1, "best")
        self.val_total = self._make_stat(grid, 2, "total")

        # Volume & Sensitivity
        vol_card = tk.Frame(main, bg=card_bg, padx=10, pady=8, highlightthickness=1, highlightbackground="#2a2d3a")
        vol_card.pack(fill="x", pady=(0, 8))
        vol_top = tk.Frame(vol_card, bg=card_bg)
        vol_top.pack(fill="x")
        vl = tk.Label(vol_top, text="", fg=fg, bg=card_bg, font=("Segoe UI", 9, "bold"))
        vl.pack(side="left")
        self._reg(vl, "volume")
        self.lbl_vol = tk.Label(vol_top, text=f"{round(self.settings.volume * 100)}%", fg="#ffcf4d", bg=card_bg, font=("Segoe UI", 9, "bold"))
        self.lbl_vol.pack(side="right")

        vol_row = tk.Frame(vol_card, bg=card_bg)
        vol_row.pack(fill="x", pady=(4, 6))
        self.var_vol = tk.IntVar(value=round(self.settings.volume * 100))
        ttk.Scale(vol_row, from_=0, to=100, variable=self.var_vol, command=self._on_vol).pack(side="left", fill="x", expand=True)
        b_intro = tk.Button(
            vol_row,
            text="Intro",
            bg="#2b2e3b",
            fg=fg,
            bd=0,
            padx=8,
            pady=4,
            font=("Segoe UI", 9),
            command=lambda: self.watcher.audio.play_intro(volume=self.settings.volume),
        )
        b_intro.pack(side="left", padx=(6, 4))
        self._reg(b_intro, "intro_btn")
        b_test = tk.Button(
            vol_row,
            text="",
            bg="#ff512f",
            fg="#ffffff",
            bd=0,
            padx=10,
            pady=4,
            font=("Segoe UI", 9, "bold"),
            command=lambda: self.watcher.audio.play_next_huss(volume=self.settings.volume, cooldown_ms=0),
        )
        b_test.pack(side="left")
        self._reg(b_test, "test_btn")

        sens_top = tk.Frame(vol_card, bg=card_bg)
        sens_top.pack(fill="x")
        sl = tk.Label(sens_top, text="", fg=fg, bg=card_bg, font=("Segoe UI", 9))
        sl.pack(side="left")
        self._reg(sl, "sens")
        self.lbl_sens = tk.Label(sens_top, text=f"{round(self.settings.sensitivity * 100)}%", fg="#ffcf4d", bg=card_bg, font=("Segoe UI", 9))
        self.lbl_sens.pack(side="right")
        self.var_sens = tk.IntVar(value=round(self.settings.sensitivity * 100))
        ttk.Scale(vol_card, from_=10, to=45, variable=self.var_sens, command=self._on_sens).pack(fill="x")

        # Options
        opt_card = tk.Frame(main, bg=card_bg, padx=10, pady=8, highlightthickness=1, highlightbackground="#2a2d3a")
        opt_card.pack(fill="x")

        self.var_shorts = tk.BooleanVar(value=self.settings.watch_shorts)
        self.var_vibe = tk.BooleanVar(value=self.settings.watch_vibe_coding)
        self.var_vibe_jump = tk.BooleanVar(value=self.settings.vibe_on_screen_jump)
        self.var_vibe_ai = tk.BooleanVar(value=self.settings.vibe_on_ai_finish)
        self.var_intro = tk.BooleanVar(value=self.settings.play_intro)
        self.var_osd = tk.BooleanVar(value=self.settings.show_osd_notification)
        self.var_all = tk.BooleanVar(value=self.settings.watch_all_windows)

        for var, key in [
            (self.var_shorts, "shorts"),
            (self.var_vibe, "vibe"),
            (self.var_vibe_jump, "vibe_jump"),
            (self.var_vibe_ai, "vibe_ai"),
            (self.var_intro, "intro_opt"),
            (self.var_osd, "osd_opt"),
            (self.var_all, "all_opt"),
        ]:
            chk = tk.Checkbutton(
                opt_card,
                text="",
                variable=var,
                fg=fg,
                bg=card_bg,
                selectcolor="#251722",
                activebackground=card_bg,
                activeforeground=fg,
                anchor="w",
                font=("Segoe UI", 9),
                command=self._save_opts,
            )
            chk.pack(fill="x")
            self._reg(chk, key)

        dir_lbl = tk.Label(opt_card, text="", fg=muted, bg=card_bg, font=("Segoe UI", 8), anchor="w")
        dir_lbl.pack(fill="x", pady=(6, 2))
        self._reg(dir_lbl, "dir_lbl")

        dir_row = tk.Frame(opt_card, bg=card_bg)
        dir_row.pack(fill="x")
        self.var_dir = tk.StringVar(value=self.settings.watch_dir)
        tk.Entry(dir_row, textvariable=self.var_dir, bg="#111217", fg=fg, insertbackground=fg, relief="flat").pack(
            side="left", fill="x", expand=True, ipady=3
        )
        tk.Button(dir_row, text="Set", bg="#2b2e3b", fg=fg, bd=0, padx=10, pady=3, command=self._save_opts).pack(
            side="left", padx=(6, 0)
        )

    def _make_stat(self, parent: tk.Frame, col: int, key: str, gold: bool = False) -> tk.Label:
        parent.grid_columnconfigure(col, weight=1)
        box = tk.Frame(parent, bg="#13141a", padx=6, pady=6)
        box.grid(row=0, column=col, sticky="ew", padx=3)
        val = tk.Label(box, text="0", fg="#ffcf4d" if gold else "#ffffff", bg="#13141a", font=("Segoe UI", 14, "bold"))
        val.pack()
        lbl = tk.Label(box, text="", fg="#9ca3af", bg="#13141a", font=("Segoe UI", 8))
        lbl.pack()
        self._reg(lbl, key)
        return val

    def _apply_i18n(self, lang: str) -> None:
        d = I18N.get(lang, I18N["both"])
        for w, key in self._i18n_map:
            if key in d:
                w.configure(text=d[key])
        for code, btn in self._lang_btns.items():
            if code == lang:
                btn.configure(bg="#ff512f", fg="#ffffff")
            else:
                btn.configure(bg="#1b1d25", fg="#9ca3af")

    def _set_lang(self, lang: str) -> None:
        self.settings.language = lang
        self._apply_i18n(lang)
        self.watcher.update_settings(self.settings)

    def _on_vol(self, _val: str) -> None:
        pct = int(self.var_vol.get())
        self.lbl_vol.configure(text=f"{pct}%")
        self.settings.volume = pct / 100.0
        self.watcher.update_settings(self.settings)

    def _on_sens(self, _val: str) -> None:
        pct = int(self.var_sens.get())
        self.lbl_sens.configure(text=f"{pct}%")
        self.settings.sensitivity = pct / 100.0
        self.watcher.update_settings(self.settings)

    def _save_opts(self) -> None:
        self.settings.enabled = self.var_enabled.get()
        self.settings.watch_shorts = self.var_shorts.get()
        self.settings.watch_vibe_coding = self.var_vibe.get()
        self.settings.vibe_on_screen_jump = self.var_vibe_jump.get()
        self.settings.vibe_on_ai_finish = self.var_vibe_ai.get()
        self.settings.play_intro = self.var_intro.get()
        self.settings.show_osd_notification = self.var_osd.get()
        self.settings.watch_all_windows = self.var_all.get()
        self.settings.watch_dir = self.var_dir.get().strip()
        self.watcher.update_settings(self.settings)

    def _drain_queue(self) -> None:
        try:
            while True:
                item = self._ui_queue.get_nowait()
                if item[0] == "osd":
                    self._osd.show(item[1], item[2])
                elif item[0] == "status":
                    self._apply_status(item[1])
        except queue.Empty:
            pass
        self.root.after(80, self._drain_queue)

    def _apply_status(self, st: LiveStatus) -> None:
        badge = {
            "shorts": "🎬 Short Video",
            "vibe": "💻 Vibe Coding",
            "other": "🖥️ Screen",
            "paused": "⏸️ Paused",
            "idle": "💤 Idle",
        }.get(st.category, st.category)

        self.lbl_mode.configure(text=f"{badge} ({st.app_label})")
        title_short = st.window_title if len(st.window_title) <= 48 else st.window_title[:45] + "..."
        self.lbl_win.configure(text=f"Window: {title_short}")
        self.lbl_evt.configure(text=f"Last: {st.last_event}")

        active_streak = (
            st.stats.current_streak
            if st.stats.last_huss_ts > 0 and (time.time() - st.stats.last_huss_ts) <= self.settings.streak_timeout_sec
            else 0
        )
        self.val_now.configure(text=f"x{active_streak}")
        self.val_best.configure(text=f"x{st.stats.best_streak}")
        self.val_total.configure(text=f"{st.stats.total_count}")

    def _on_close(self) -> None:
        set_osd_callback(None)
        self.watcher.stop()
        self.root.destroy()

    def run(self) -> int:
        self.root.mainloop()
        return 0


def launch_tk_gui(watch_dir: str = "", all_windows: bool = False) -> int:
    app = HussTkApp(watch_dir=watch_dir, all_windows=all_windows)
    return app.run()
