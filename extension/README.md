# HUSS Scroll Sound Extension (Firefox & Brave)

เล่นเสียง **HUSS** ทันทีเวลาเลื่อนดูคลิปสั้นบน **TikTok**, **Instagram Reels**, **Facebook Reels**, และ **YouTube Shorts** พร้อมระบบ **Combo Streak HUD** นับคอมโบการเลื่อนแบบเรียลไทม์!

Play the iconic **HUSS** sound effect whenever you scroll through short-form videos on **TikTok**, **Instagram Reels**, **Facebook Reels**, and **YouTube Shorts**, complete with a live **Combo Streak Counter**.

---

## Features / ฟีเจอร์หลัก

- **4 แพลตฟอร์มยอดนิยม:** TikTok, YouTube Shorts, Instagram Reels, Facebook Reels
- **ลำดับเสียงแบบใหม่ (`in_this_town.mp3` -> `Huss1` -> `Huss2` -> `Huss3`):** เล่นเสียงเริ่ม `in_this_town.mp3` ก่อนเริ่มไถฟีด และเมื่อไถลงไปคลิปใหม่จะวนเสียง `Huss1 -> Huss2 -> Huss3` ต่อเนื่อง
- **กันการนับซ้ำเมื่อเลื่อนขึ้นดูคลิปเดิม:** ตรวจจับทิศทางการเลื่อนและบันทึกคลิปที่เคยดูแล้ว เลื่อนขึ้นหรือย้อนกลับมาดูคลิปเดิมจะไม่นับคอมโบและไม่เล่นเสียงซ้ำ
- **Stop & Replay:** เลื่อนคลิปเร็วกว่าความยาวเสียงจะตัดเสียงเดิมและเล่นใหม่ทันที (สามารถเปิดให้ซ้อนกันได้ในเมนู)
- **Live Combo Streak HUD:** แสดงคอมโบ `HUSS x1, x2, x5...` มุมขวาบนพร้อมแถบเวลานับถอยหลัง และบันทึกสถิติสูงสุด (Best Streak) + จำนวนทั้งหมด (Total)
- **2 โหมดการเล่นเสียง:**
  - `Clip Switch / สลับคลิป` (ค่าเริ่มต้น): ดังเมื่อเปลี่ยนคลิปใหม่
  - `Scroll Gesture / ทุกการเลื่อน`: ดังตามจังหวะการเลื่อนเมาส์/ปุ่มลูกศร (มี Cooldown กันเสียงรัว)
- **Popup Settings 2 ภาษา (TH / EN / TH+EN):** ปรับระดับเสียง, ทดสอบเสียง, เปิด/ปิดแยกแพลตฟอร์ม, รีเซ็ตสถิติ
- **Offline & CSP-Safe:** เสียงถูกฝังไว้ในตัว Extension ใช้งานได้ทันทีโดยไม่ต้องโหลดจากเน็ต

---

## Installation / วิธีติดตั้ง

### 1. Brave (หรือ Chrome / Edge)
1. เปิดเบราว์เซอร์ Brave แล้วไปที่ `brave://extensions`
2. เปิดสวิตช์ **Developer mode** (โหมดนักพัฒนาซอฟต์แวร์) มุมขวาบน
3. กดปุ่ม **Load unpacked** (โหลดส่วนขยายที่แตกไฟล์แล้ว)
4. เลือกโฟลเดอร์ `/home/bestz/Projects/Huss_ext`

> **หมายเหตุสำหรับ Brave:** อาจมีข้อความแจ้งเตือนเล็กน้อยเรื่อง `browser_specific_settings` (ซึ่งเป็นคีย์สำหรับ Firefox) สามารถใช้งานได้ตามปกติ

### 2. Firefox
1. เปิด Firefox แล้วไปที่ `about:debugging#/runtime/this-firefox`
2. กดปุ่ม **Load Temporary Add-on...**
3. เลือกไฟล์ `manifest.json` ในโฟลเดอร์ `/home/bestz/Projects/Huss_ext`

---

## Verification / ทดสอบโค้ด

```bash
node --check shared/config.js shared/huss-audio-data.js content/audio-engine.js content/combo-hud.js content/detectors.js content/content-main.js popup/popup.js
node tests/config.test.js
```
