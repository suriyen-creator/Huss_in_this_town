# 🔥 HUSS In This Town

**English** | [ภาษาไทย](README.th.md)

> **Cross-Platform Browser Extension & Desktop Screen Watcher that plays the `HUSS` sound effect with a `0.5s` center-screen `HUSS!` pop and live Combo Streak HUD while scrolling short-form videos or Vibe Coding.**

---

## 🎬 Demo

| Demo 1 | Demo 2 |
| :---: | :---: |
| ![HUSS Demo 1](screenshot/2026-11-29%2016-18-25.gif) | ![HUSS Demo 2](screenshot/2026-11-29%2016-35-36.gif) |

---

## ✨ Highlights

- **Audio Sequence:** Plays **`in_this_town.mp3`** when entering a feed or coding context, then cycles **`Huss1` → `Huss2` → `Huss3`** on every new clip or trigger.
- **0.5s Center Pop + Live Combo Streak HUD:** Pops a bold **`HUSS!`** splash in the center of the screen for `0.5s` alongside a live combo counter (`COMBO`, `STREAK`, `MEGA`, `ULTRA`, `GODLIKE`).
- **Stop & Replay (CSP-Safe):** Cuts the previous sound immediately when scrolling fast (with an optional overlap toggle). Browser audio is pre-decoded in memory via Web Audio API—zero network requests and immune to strict site CSPs.
- **Anti-Repeat & Scroll-Up Filtering:** Scrolling up or revisiting a previously watched clip does **not** re-trigger audio or inflate your combo streak.
- **Dual Setup:**
  1. **[`extension/`](extension/)** — Manifest V3 browser extension for **Brave / Chrome / Edge** and **Firefox** (`TH/EN`, `ไทย`, `EN` popup UI).
  2. **[`desktop-watcher/`](desktop-watcher/)** — Cross-platform **Windows 10/11** & **Linux (Wayland/Hyprland)** screen & **Vibe Coding** watcher.

---

## 📁 Repository Structure

```text
Huss_in_this_town/
├── extension/                 # Manifest V3 Browser Extension (Brave, Chrome, Firefox)
│   ├── manifest.json
│   ├── assets/                # Icons and bundled MP3s
│   ├── content/               # Audio engine, combo HUD, platform detectors
│   ├── popup/                 # Bilingual settings & stats popup
│   ├── shared/                # Config, URL matching, Base64 audio bundle
│   └── tests/                 # Node.js unit tests
├── desktop-watcher/           # Desktop Screen & Vibe Coding Watcher (Windows + Linux)
│   ├── watcher.py             # Core loop & CLI (--cli)
│   ├── gui.py                 # GTK4 control panel (Linux)
│   ├── gui_tk.py              # Tkinter dark UI + floating Combo & 0.5s HUSS! OSD (Windows)
│   ├── window_detector.py     # Win32 ctypes (Windows) + hyprctl (Linux)
│   ├── screen_capture.py      # GDI BitBlt / mss (Windows) + grim (Linux)
│   ├── audio.py               # Native winmm MCI (Windows) + ffplay/mpv/paplay (Linux)
│   ├── workspace_watcher.py   # Optional file-save watcher for Vibe Coding
│   ├── run.bat                # Windows launcher
│   └── run.sh                 # Linux launcher
├── screenshot/                # Demo GIF recordings
└── Huss_sound/                # Original MP3 assets (in_this_town, Huss1, Huss2, Huss3)
```

---

## 1. 🧩 Browser Extension (`extension/`)

Supports **TikTok**, **YouTube Shorts**, **Instagram Reels**, **Facebook Reels**, and **Chess.com** (triggers on every move/puzzle progression).

### Installation

#### Brave / Chrome / Edge
1. Open `brave://extensions` (or `chrome://extensions`).
2. Enable **Developer mode** (top-right toggle).
3. Click **Load unpacked** and select the [`extension/`](extension/) folder.

#### Firefox
1. Open `about:debugging#/runtime/this-firefox`.
2. Click **Load Temporary Add-on...**.
3. Select [`extension/manifest.json`](extension/manifest.json).

### Extension Features
- **Trigger Modes:** `Clip Switch` (default, triggers once per new unseen clip) or `Scroll Gesture`.
- **Popup Controls:** Master ON/OFF, Volume slider, `Intro` & `HUSS 1-2-3` test buttons, per-platform toggles, Combo HUD toggle, Overlap toggle, and `TH/EN` language switcher.

---

## 2. 🖥️ Desktop Screen & Vibe Coding Watcher (`desktop-watcher/`)

Works outside the browser or without extensions—including **scrcpy** phone mirrors, desktop apps, IDEs, terminals, and AI web chats.

### What It Detects
- **Short-Form Video Windows:** `TikTok`, `YouTube Shorts`, `Instagram Reels`, `Facebook Reels`, and `scrcpy`. Uses adaptive frame-change detection with perceptual thumbnail history and vertical scroll estimation to ignore upward scrolls and revisited clips.
- **Vibe Coding Mode:** Automatically activates in IDEs (`VS Code`, `Cursor`, `Windsurf`, `Antigravity`, `Zed`, `Neovim`, JetBrains), terminals (`Windows Terminal`, `PowerShell`, `Kitty`, `Alacritty`, `WezTerm`, etc.), and AI chat tabs (`Claude`, `ChatGPT`, `Gemini`, `DeepSeek`, `v0`, `Lovable`, `Bolt`):
  - **Screen Jump / Code Scroll:** Triggers when scrolling through code or switching output views.
  - **AI Stream Finish:** Triggers when AI output finishes streaming and settles.
  - **Workspace File Watcher (`--watch-dir`):** Triggers when code files are created or saved in your project directory.

### Windows 10 / 11 Setup
1. Install **Python 3.10+** (check **Add Python to PATH** during installation).
2. Install dependencies (`numpy` is required; `mss` is optional for faster screen capture, otherwise built-in GDI `BitBlt` is used):
   ```powershell
   pip install -r desktop-watcher\requirements.txt
   ```
3. Double-click `desktop-watcher\run.bat` to open the **Tkinter Dark GUI** and floating **Combo + 0.5s HUSS! OSD**, or run via terminal:
   ```powershell
   # Launch GUI + floating Combo OSD
   .\desktop-watcher\run.bat

   # Or run headless CLI with Vibe Coding file-save watcher
   .\desktop-watcher\run.bat --cli --watch-dir C:\path\to\your\project -v
   ```
   > Audio plays natively via Windows `winmm` (`mciSendStringW`)—no `ffmpeg` installation required.

### Linux (Wayland / Hyprland) Setup
Requires `python-numpy`, `grim`, `hyprctl`, and `ffplay` (or `mpv` / `paplay`), plus `python-gobject` (GTK 4) for the GUI and `notify-send` for Combo OSD notifications:
```bash
# Launch GTK4 GUI
./desktop-watcher/run.sh

# Or run headless CLI with Vibe Coding file-save watcher
./desktop-watcher/run.sh --cli --watch-dir /path/to/your/project -v
```

### CLI Options
```text
--cli            Run headless in terminal without a GUI window
--watch-dir DIR  Watch a project directory for code file changes during Vibe Coding
--all-windows    Enable screen-jump detection on all windows (fallback mode)
-v, --verbose    Print live detection status and streak updates in CLI mode
```

---

## 🧪 Running Tests

```bash
# Browser Extension unit tests (10 cases)
node extension/tests/config.test.js

# Desktop Watcher unit tests (8 cases)
python3 -m unittest discover -s desktop-watcher/tests -v
```
