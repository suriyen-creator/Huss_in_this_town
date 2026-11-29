# 🔥 HUSS In This Town

[English](README.md) | **ภาษาไทย**

> **ส่วนขยายเบราว์เซอร์ (Firefox / Brave) และโปรแกรมจับหน้าจอ + Vibe Coding (Windows / Linux) ที่เล่นเสียง `HUSS` พร้อมตัวอักษรใหญ่ `HUSS!` เด้งกลางจอ 0.5 วิ และ Combo Streak HUD**

---

## 🎬 ตัวอย่างการใช้งาน (Demo)

| ตัวอย่างที่ 1 | ตัวอย่างที่ 2 |
| :---: | :---: |
| ![HUSS Demo 1](screenshot/2026-11-29%2016-18-25.gif) | ![HUSS Demo 2](screenshot/2026-11-29%2016-35-36.gif) |

---

## ✨ ฟีเจอร์เด่น

- **ลำดับเสียงแบบเป๊ะ:** เล่น **`in_this_town.mp3`** ตอนเข้าหน้าฟีดหรือโหมดเขียนโค้ด จากนั้นวน **`Huss1` → `Huss2` → `Huss3`** ทุกครั้งที่เลื่อนไปคลิปใหม่
- **ตัวอักษรใหญ่ `HUSS!` กลางจอ 0.5 วิ + Combo Streak HUD:** เด้งคำว่า **`HUSS!`** กลางจอ 0.5 วินาทีแบบไม่บังคลิก พร้อมการ์ดนับคอมโบ (`COMBO`, `STREAK`, `MEGA`, `ULTRA`, `GODLIKE`)
- **Stop & Replay (ปลอดภัยจาก CSP):** ไถคลิปไวเสียงเดิมจะถูกตัดแล้วเล่นใหม่ทันที (เลือกเปิดเล่นซ้อนกันได้) โดยฝังเสียงแบบ Base64 ใน Memory ไม่ต้องโหลดจากเน็ต
- **ไม่นับซ้ำเวลาเลื่อนขึ้นดูคลิปเดิม:** ตรวจจับทิศทางการเลื่อนและจดจำคลิปที่เคยดูแล้ว (เลื่อนขึ้นหรือย้อนกลับคลิปเดิมจะไม่ดังและไม่นับ Combo)
- **ใช้งานได้ 2 รูปแบบ:**
  1. **[`extension/`](extension/)** — Browser Extension (Manifest V3) สำหรับ **Brave / Chrome / Edge** และ **Firefox** (เมนู Popup เลือกภาษาได้ `TH/EN`, `ไทย`, `EN`)
  2. **[`desktop-watcher/`](desktop-watcher/)** — ตัวจับหน้าจอและ **Vibe Coding** สำหรับ **Windows 10/11** และ **Linux (Wayland / Hyprland)**

---

## 📁 โครงสร้างโปรเจกต์

```text
Huss_in_this_town/
├── extension/                 # Browser Extension (Brave, Chrome, Firefox)
│   ├── manifest.json
│   ├── assets/                # ไอคอนและไฟล์เสียง MP3
│   ├── content/               # ระบบเสียง, Combo HUD + ตัวอักษร 0.5 วิ, ตัวจับแพลตฟอร์ม
│   ├── popup/                 # หน้าตั้งค่าและสถิติ (TH/EN)
│   ├── shared/                # Config, ตัวเช็ก URL, ไฟล์เสียง Base64
│   └── tests/                 # Unit tests (Node.js)
├── desktop-watcher/           # ตัวจับหน้าจอ & Vibe Coding (Windows + Linux)
│   ├── watcher.py             # Core loop & CLI (--cli)
│   ├── gui.py                 # หน้าต่างควบคุม GTK4 (Linux)
│   ├── gui_tk.py              # หน้าต่าง Tkinter + Floating Combo & HUSS! 0.5s OSD (Windows)
│   ├── window_detector.py     # Win32 ctypes (Windows) + hyprctl (Linux)
│   ├── screen_capture.py      # GDI BitBlt / mss (Windows) + grim (Linux)
│   ├── audio.py               # Windows native winmm MCI / ffplay / mpv / paplay
│   ├── workspace_watcher.py   # ตรวจจับการแก้ไข/เซฟไฟล์ระหว่าง Vibe Coding
│   ├── run.bat                # ตัวเปิดสำหรับ Windows
│   └── run.sh                 # ตัวเปิดสำหรับ Linux
├── screenshot/                # ไฟล์ GIF ตัวอย่างการใช้งาน
└── Huss_sound/                # ไฟล์เสียงต้นฉบับ (in_this_town, Huss1, Huss2, Huss3)
```

---

## 1. 🧩 Browser Extension (`extension/`)

รองรับ **TikTok**, **YouTube Shorts**, **Instagram Reels**, **Facebook Reels**, และ **Chess.com** (ดังทุกครั้งที่เดินหมากหรือขยับใน Puzzle/Analysis)

### วิธีติดตั้ง

#### Brave / Chrome / Edge
1. เปิด `brave://extensions` (หรือ `chrome://extensions`)
2. เปิดสวิตช์ **Developer mode** มุมขวาบน
3. กด **Load unpacked** แล้วเลือกโฟลเดอร์ [`extension/`](extension/)

#### Firefox
1. เปิด `about:debugging#/runtime/this-firefox`
2. กดปุ่ม **Load Temporary Add-on...**
3. เลือกไฟล์ [`extension/manifest.json`](extension/manifest.json)

### ฟีเจอร์ใน Popup
- **โหมดทริกเกอร์:** `สลับคลิป / Clip Switch` (ค่าเริ่มต้น ดังเมื่อเจอคลิปใหม่) หรือ `ทุกการเลื่อน / Scroll Gesture`
- **ตัวควบคุม:** เปิด/ปิดหลัก, ปรับความดังเสียง, ปุ่มทดสอบ `Intro` และ `🔊 HUSS 1-2-3`, สวิตช์เปิด-ปิดแยกแต่ละแพลตฟอร์ม, เปิด/ปิด Combo HUD, เปิด/ปิดเสียงซ้อน, และสลับภาษา `TH/EN`

---

## 2. 🖥️ Desktop Screen & Vibe Coding Watcher (`desktop-watcher/`)

ใช้จับภาพหน้าจอนอกเบราว์เซอร์ได้ด้วย—ทั้งจอมือถือที่ Mirror ผ่าน **`scrcpy`**, แอปเดสก์ท็อป, IDE, Terminal และหน้า AI Web Chat

### สิ่งที่ตรวจจับได้
- **หน้าต่างคลิปสั้น:** `TikTok`, `YouTube Shorts`, `Instagram Reels`, `Facebook Reels` และ `scrcpy` พร้อมระบบวิเคราะห์เฟรมภาพและประวัติคลิปที่ดูแล้ว เพื่อกันการเลื่อนขึ้นและคลิปซ้ำ
- **โหมด Vibe Coding:** ทำงานอัตโนมัติใน IDE (`VS Code`, `Cursor`, `Windsurf`, `Antigravity`, `Zed`, `Neovim`, JetBrains), Terminal (`Windows Terminal`, `PowerShell`, `Kitty`, `Alacritty`, `WezTerm` ฯลฯ) และหน้า AI Chat (`Claude`, `ChatGPT`, `Gemini`, `DeepSeek`, `v0`, `Lovable`, `Bolt`):
  - **Screen Jump / เลื่อนโค้ด:** ดังเมื่อเลื่อนดูโค้ดหรือสลับหน้าผลลัพธ์
  - **AI Stream Finish:** ดังเมื่อ AI พิมพ์คำตอบ/โค้ดเสร็จ
  - **Workspace File Watcher (`--watch-dir`):** ดังเมื่อมีการสร้าง/แก้ไข/เซฟไฟล์โค้ดในโฟลเดอร์โปรเจกต์

### วิธีใช้งานบน Windows 10 / 11
1. ติดตั้ง **Python 3.10+** (อย่าลืมติ๊ก **Add Python to PATH** ตอนติดตั้ง)
2. ติดตั้งแพ็กเกจที่ต้องใช้ (`numpy` จำเป็น, ส่วน `mss` เสริมความเร็วได้ ถ้าไม่มีจะใช้ GDI `BitBlt` ในตัว):
   ```powershell
   pip install -r desktop-watcher\requirements.txt
   ```
3. ดับเบิลคลิกไฟล์ `desktop-watcher\run.bat` เพื่อเปิดหน้าต่าง **Tkinter Dark GUI** พร้อม **Floating Combo & HUSS! 0.5s OSD** หรือรันใน Terminal:
   ```powershell
   # เปิดแบบ GUI + Floating OSD
   .\desktop-watcher\run.bat

   # หรือรันแบบ CLI พร้อมจับโฟลเดอร์โปรเจกต์ตอน Vibe Coding
   .\desktop-watcher\run.bat --cli --watch-dir C:\path\to\your\project -v
   ```
   > บน Windows เล่นเสียงผ่าน `winmm` (`mciSendStringW`) ในตัว ไม่ต้องลง `ffmpeg` เพิ่ม

### วิธีใช้งานบน Linux (Wayland / Hyprland)
ต้องมี `python-numpy`, `grim`, `hyprctl`, และ `ffplay` (หรือ `mpv` / `paplay`), พร้อม `python-gobject` (GTK 4) สำหรับ GUI และ `notify-send` สำหรับแจ้งเตือน Combo:
```bash
# เปิดหน้าต่างควบคุม GTK4 GUI
./desktop-watcher/run.sh

# หรือรันแบบ CLI พร้อมจับโฟลเดอร์โปรเจกต์
./desktop-watcher/run.sh --cli --watch-dir /path/to/your/project -v
```

### คำสั่ง CLI เสริม
```text
--cli            รันแบบไม่มีหน้าต่าง GUI ใน Terminal
--watch-dir DIR  เฝ้าดูการเซฟ/แก้ไขไฟล์โค้ดในโฟลเดอร์ที่กำหนดตอน Vibe Coding
--all-windows    เปิดจับการเปลี่ยนหน้าจอในทุกหน้าต่าง
-v, --verbose    แสดงสถานะและ Combo แบบเรียลไทม์ใน Terminal
```

---

## 🧪 คำสั่งทดสอบอัตโนมัติ

```bash
# ทดสอบ Browser Extension (10 เคส)
node extension/tests/config.test.js

# ทดสอบ Desktop Watcher (8 เคส)
python3 -m unittest discover -s desktop-watcher/tests -v
```
