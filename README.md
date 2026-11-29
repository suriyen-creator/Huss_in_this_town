# 🔥 HUSS In This Town (`Huss_ext`)

> **Browser Extension + Cross-Platform Desktop Screen & Vibe Coding Watcher (Windows & Linux)**

เล่นเสียง **`in_this_town.mp3`** ตอนเข้าโหมดก่อนเริ่มไถฟีด และวนเสียง **`Huss1` → `Huss2` → `Huss3`** พร้อมระบบ **Combo Streak** เมื่อเลื่อนคลิปสั้น (**TikTok**, **Instagram Reels**, **Facebook Reels**, **YouTube Shorts**) หรือตอนกำลัง **Vibe Coding**!

Plays **`in_this_town.mp3`** on entry, then cycles **`Huss1 → Huss2 → Huss3`** with a live **Combo Streak** counter while scrolling short-form videos or **Vibe Coding** on **Windows** and **Linux**.

---

## 📁 โครงสร้างโปรเจกต์ (Project Structure)

```text
Huss_in_this_town/
├── extension/             # Browser Extension (Manifest V3 สำหรับ Firefox & Brave/Chrome)
├── desktop-watcher/       # Desktop Screen & Vibe Coding Watcher (Windows 10/11 + Linux Hyprland)
│   ├── gui.py             # GTK4 UI (Linux)
│   ├── gui_tk.py          # Tkinter Dark UI + Floating Combo OSD (Windows)
│   ├── watcher.py         # Core Loop + CLI (--cli)
│   ├── window_detector.py # Win32 ctypes (Windows) + hyprctl (Linux)
│   ├── screen_capture.py  # GDI BitBlt / mss (Windows) + grim (Linux) + numpy frame analyzer
│   ├── audio.py           # Windows native winmm MCI / ffplay / mpv (Stop & Replay)
│   ├── workspace_watcher.py # ตรวจจับการแก้ไข/เซฟไฟล์ระหว่าง Vibe Coding
│   ├── run.bat            # ตัวเปิดสำหรับ Windows
│   └── run.sh             # ตัวเปิดสำหรับ Linux
└── Huss_sound/            # ไฟล์เสียงต้นฉบับ (in_this_town.mp3, Huss1.mp3, Huss2.mp3, Huss3.mp3)
```

---

## 1. 🧩 Browser Extension (`extension/`)

ใช้ได้ทั้ง **Windows**, **Linux**, และ **macOS** บนเบราว์เซอร์ตระกูล Chromium และ Firefox:

### ฟีเจอร์ (Features)
- **4 แพลตฟอร์ม:** TikTok, YouTube Shorts, Instagram Reels, Facebook Reels
- **ลำดับเสียง:** เล่น `in_this_town.mp3` ก่อนเริ่มไถฟีด แล้ววน `Huss1 → Huss2 → Huss3` ทุกครั้งที่เลื่อนไปคลิปใหม่
- **ไม่นับซ้ำเวลาเลื่อนขึ้นดูคลิปเดิม:** ตรวจจับทิศทางการเลื่อนและจดจำคลิปที่ดูไปแล้ว (เลื่อนขึ้นหรือย้อนกลับคลิปเดิมจะไม่ดังและไม่นับ Combo)
- **Stop & Replay (CSP-Safe):** ตัดเสียงเดิมและเล่นใหม่ทันทีเมื่อไถคลิปไว
- **Combo Streak HUD:** แสดงตัวนับ `HUSS x1, x2, x5...` มุมขวาบนพร้อมแถบเวลานับถอยหลัง
- **Popup 2 ภาษา (`TH/EN`, `ไทย`, `EN`):** ปรับเสียง, ทดสอบ `Intro` / `HUSS 1-2-3`, สลับโหมด, และเปิด-ปิดแยกเว็บ

### วิธีติดตั้ง (Installation)
- **Brave / Chrome / Edge:**
  1. เปิด `brave://extensions` (หรือ `chrome://extensions`)
  2. เปิด **Developer mode** มุมขวาบน
  3. กด **Load unpacked** แล้วเลือกโฟลเดอร์ `extension/`
- **Firefox:**
  1. เปิด `about:debugging#/runtime/this-firefox`
  2. กด **Load Temporary Add-on...** แล้วเลือกไฟล์ `extension/manifest.json`

---

## 2. 🖥️ Desktop Screen & Vibe Coding Watcher (`desktop-watcher/`)

ตัวจับภาพหน้าจอและติดตามหน้าต่างใช้งาน (ไม่ต้องแก้เว็บหรือลง Extension ก็ใช้ได้ รวมทั้งดูมือถือผ่าน `scrcpy` และตอน **Vibe Coding**!)

### ฟีเจอร์ (Features)
- **Short Videos (`TikTok` / `YT Shorts` / `IG Reels` / `FB Reels` / `scrcpy`):**
  - ตรวจจับการเปลี่ยนเฟรมภาพเมื่อเลื่อนคลิปใหม่ พร้อมกรองการเลื่อนขึ้นและคลิปเดิมที่เคยเห็นแล้ว
- **Vibe Coding Mode (IDE / Terminal / AI Chat):**
  - รองรับ VS Code, Cursor, Antigravity, Windsurf, Zed, Neovim, Windows Terminal, PowerShell, Kitty, Alacritty, Claude, ChatGPT, Gemini, DeepSeek
  - **Screen Scroll / Jump:** ดังเมื่อเลื่อนดูโค้ดหรือสลับผลลัพธ์
  - **AI Finish Detection:** ดังเมื่อ AI หยุดพิมพ์ข้อความ/โค้ดเสร็จ (`vibe-ai-finish`)
  - **Workspace File Watcher (`--watch-dir`):** ดังเมื่อมีการสร้าง/แก้ไข/เซฟไฟล์โค้ดในโฟลเดอร์โปรเจกต์
- **Combo OSD & GUI:**
  - **Windows:** หน้าต่าง **Tkinter Dark UI** + Floating Combo OSD มุมขวาบน พร้อมเล่นเสียง MP3 ผ่าน **Windows `winmm` ในตัว** (ไม่ต้องลง ffmpeg เพิ่ม!)
  - **Linux (Hyprland):** หน้าต่าง **GTK4 UI** + แจ้งเตือน `notify-send`

### วิธีใช้งานบน Windows 10 / 11
1. ติดตั้ง [Python 3.10+](https://www.python.org/downloads/) (ติ๊ก **Add Python to PATH** ตอนติดตั้ง)
2. ติดตั้ง dependency (`numpy` และแนะนำ `mss` เพื่อความลื่นสูงสุด):
   ```powershell
   pip install -r desktop-watcher\requirements.txt
   ```
3. ดับเบิลคลิกไฟล์ `desktop-watcher\run.bat` เพื่อเปิดหน้าต่างควบคุม (หรือรันผ่าน PowerShell/CMD):
   ```powershell
   # เปิดแบบ GUI + Floating Combo OSD
   .\desktop-watcher\run.bat

   # หรือรันแบบ CLI ใน Terminal พร้อมจับโฟลเดอร์โปรเจกต์ตอน Vibe Coding
   .\desktop-watcher\run.bat --cli --watch-dir C:\path\to\your\project -v
   ```

### วิธีใช้งานบน Linux (Arch / Wayland / Hyprland)
ต้องมี `python-numpy`, `grim`, `hyprctl`, และ `ffplay` (หรือ `mpv`) + `python-gobject` (สำหรับ GTK4 GUI):
```bash
# เปิดหน้าต่างควบคุม GTK4 GUI
./desktop-watcher/run.sh

# หรือรันแบบ CLI พร้อมจับโฟลเดอร์โปรเจกต์
./desktop-watcher/run.sh --cli --watch-dir /path/to/your/project -v
```

---

## 🧪 Automated Tests

```bash
# ตรวจสอบ Extension (9 tests)
node extension/tests/config.test.js

# ตรวจสอบ Desktop Watcher (8 tests)
python3 -m unittest discover -s desktop-watcher/tests -v
```
