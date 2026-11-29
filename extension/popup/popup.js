(function () {
  "use strict";

  const {
    DEFAULT_SETTINGS,
    DEFAULT_STATS,
    mergeSettings,
    getExtApi,
    storageGet,
    storageSet
  } = window.HUSS_CONFIG;

  const I18N = {
    both: {
      subtitle: "เสียง HUSS / Short-Video FX",
      streakTitle: "🔥 คอมโบสตรีค / HUSS Combo Streak",
      resetStats: "รีเซ็ต / Reset",
      currentStreak: "ปัจจุบัน / Now",
      bestStreak: "สูงสุด / Best",
      totalHuss: "ทั้งหมด / Total",
      volumeLabel: "ระดับเสียง / Volume",
      testIntro: "Intro",
      testSound: "🔊 HUSS 1-2-3",
      triggerModeLabel: "จังหวะเล่นเสียง / Trigger Mode",
      modeClip: "สลับคลิป / Clip Switch",
      modeScroll: "ทุกการเลื่อน / Scroll",
      playIntroLabel: "เสียงเริ่มก่อนไถ (In this town)",
      showHudLabel: "แสดงตัวนับคอมโบบนจอ / Show Combo HUD",
      overlapLabel: "เล่นเสียงซ้อนกัน / Overlap Audio",
      cooldownLabel: "กันเสียงรัว / Cooldown",
      platformsLabel: "แพลตฟอร์ม / Platforms"
    },
    th: {
      subtitle: "เอฟเฟกต์เสียงเวลาเลื่อนคลิป",
      streakTitle: "🔥 คอมโบสตรีค HUSS",
      resetStats: "รีเซ็ต",
      currentStreak: "คอมโบตอนนี้",
      bestStreak: "สถิติสูงสุด",
      totalHuss: "HUSS ทั้งหมด",
      volumeLabel: "ระดับเสียง",
      testIntro: "Intro",
      testSound: "🔊 HUSS 1-2-3",
      triggerModeLabel: "จังหวะการเล่นเสียง",
      modeClip: "เมื่อสลับคลิป",
      modeScroll: "ทุกครั้งที่เลื่อน",
      playIntroLabel: "เล่นเสียงเริ่มก่อนไถ (In this town)",
      showHudLabel: "แสดงตัวนับคอมโบบนหน้าจอ",
      overlapLabel: "เล่นเสียงซ้อนกัน (ไม่ตัดเสียงเดิม)",
      cooldownLabel: "ระยะหน่วงกันเสียงรัว",
      platformsLabel: "แพลตฟอร์มที่เปิดใช้งาน"
    },
    en: {
      subtitle: "Short-video scroll sound FX",
      streakTitle: "🔥 HUSS Combo Streak",
      resetStats: "Reset",
      currentStreak: "Current",
      bestStreak: "Best",
      totalHuss: "Total",
      volumeLabel: "Volume",
      testIntro: "Intro",
      testSound: "🔊 HUSS 1-2-3",
      triggerModeLabel: "Trigger Mode",
      modeClip: "Clip Switch",
      modeScroll: "Scroll Gesture",
      playIntroLabel: "Play Intro Before Scroll (In this town)",
      showHudLabel: "Show On-Screen Combo HUD",
      overlapLabel: "Overlap Audio (Don't Cut)",
      cooldownLabel: "Anti-Spam Cooldown",
      platformsLabel: "Enabled Platforms"
    }
  };

  let settings = mergeSettings(DEFAULT_SETTINGS);
  let stats = Object.assign({}, DEFAULT_STATS);
  const previewEngine = new window.HussAudioEngine();

  const els = {
    enabledToggle: document.getElementById("enabledToggle"),
    currentStreakVal: document.getElementById("currentStreakVal"),
    bestStreakVal: document.getElementById("bestStreakVal"),
    totalCountVal: document.getElementById("totalCountVal"),
    resetStatsBtn: document.getElementById("resetStatsBtn"),
    volumeSlider: document.getElementById("volumeSlider"),
    volumeVal: document.getElementById("volumeVal"),
    testIntroBtn: document.getElementById("testIntroBtn"),
    testSoundBtn: document.getElementById("testSoundBtn"),
    modeClipBtn: document.getElementById("modeClipBtn"),
    modeScrollBtn: document.getElementById("modeScrollBtn"),
    playIntroToggle: document.getElementById("playIntroToggle"),
    showHudToggle: document.getElementById("showHudToggle"),
    overlapToggle: document.getElementById("overlapToggle"),
    cooldownSlider: document.getElementById("cooldownSlider"),
    cooldownVal: document.getElementById("cooldownVal"),
    langButtons: Array.from(document.querySelectorAll(".lang-btn")),
    platformInputs: Array.from(document.querySelectorAll("[data-platform]"))
  };

  function applyI18n(lang) {
    const dict = I18N[lang] || I18N.both;
    document.querySelectorAll("[data-i18n]").forEach((node) => {
      const key = node.getAttribute("data-i18n");
      if (dict[key]) {
        node.textContent = dict[key];
      }
    });
    els.langButtons.forEach((btn) => {
      btn.classList.toggle("active", btn.getAttribute("data-lang") === lang);
    });
  }

  function renderStats() {
    const timeoutMs = (settings.streakTimeoutSec || 12) * 1000;
    const isStreakActive =
      stats.lastHussTimestamp > 0 &&
      Date.now() - stats.lastHussTimestamp <= timeoutMs;
    const displayStreak = isStreakActive ? stats.currentStreak : 0;

    els.currentStreakVal.textContent = `x${displayStreak}`;
    els.bestStreakVal.textContent = `x${stats.bestStreak || 0}`;
    els.totalCountVal.textContent = `${stats.totalCount || 0}`;
  }

  function renderSettings() {
    els.enabledToggle.checked = settings.enabled;
    const volPct = Math.round(settings.volume * 100);
    els.volumeSlider.value = String(volPct);
    els.volumeVal.textContent = `${volPct}%`;

    els.modeClipBtn.classList.toggle("active", settings.triggerMode === "clip");
    els.modeScrollBtn.classList.toggle("active", settings.triggerMode === "scroll");

    els.playIntroToggle.checked = settings.playIntro;
    els.showHudToggle.checked = settings.showComboHud;
    els.overlapToggle.checked = settings.overlapAudio;
    els.cooldownSlider.value = String(settings.cooldownMs);
    els.cooldownVal.textContent = `${settings.cooldownMs}ms`;

    els.platformInputs.forEach((input) => {
      const key = input.getAttribute("data-platform");
      input.checked = Boolean(settings.platforms && settings.platforms[key]);
    });

    applyI18n(settings.language);
    renderStats();
  }

  async function saveSettings(patch) {
    settings = mergeSettings(Object.assign({}, settings, patch));
    renderSettings();
    await storageSet({ settings });
  }

  function bindEvents() {
    els.enabledToggle.addEventListener("change", () => {
      saveSettings({ enabled: els.enabledToggle.checked });
    });

    els.volumeSlider.addEventListener("input", () => {
      const pct = Number(els.volumeSlider.value);
      els.volumeVal.textContent = `${pct}%`;
      saveSettings({ volume: pct / 100 });
    });

    els.testIntroBtn.addEventListener("click", () => {
      previewEngine.playIntro({
        volume: settings.volume,
        overlapAudio: settings.overlapAudio
      });
    });

    els.testSoundBtn.addEventListener("click", () => {
      previewEngine.playNextHuss({
        volume: settings.volume,
        overlapAudio: settings.overlapAudio,
        cooldownMs: 0,
        ignoreCooldown: true
      });
    });

    els.modeClipBtn.addEventListener("click", () => {
      saveSettings({ triggerMode: "clip" });
    });

    els.modeScrollBtn.addEventListener("click", () => {
      saveSettings({ triggerMode: "scroll" });
    });

    els.playIntroToggle.addEventListener("change", () => {
      saveSettings({ playIntro: els.playIntroToggle.checked });
    });

    els.showHudToggle.addEventListener("change", () => {
      saveSettings({ showComboHud: els.showHudToggle.checked });
    });

    els.overlapToggle.addEventListener("change", () => {
      saveSettings({ overlapAudio: els.overlapToggle.checked });
    });

    els.cooldownSlider.addEventListener("input", () => {
      const ms = Number(els.cooldownSlider.value);
      els.cooldownVal.textContent = `${ms}ms`;
      saveSettings({ cooldownMs: ms });
    });

    els.langButtons.forEach((btn) => {
      btn.addEventListener("click", () => {
        saveSettings({ language: btn.getAttribute("data-lang") });
      });
    });

    els.platformInputs.forEach((input) => {
      input.addEventListener("change", () => {
        const key = input.getAttribute("data-platform");
        const nextPlatforms = Object.assign({}, settings.platforms, {
          [key]: input.checked
        });
        saveSettings({ platforms: nextPlatforms });
      });
    });

    els.resetStatsBtn.addEventListener("click", async () => {
      stats = Object.assign({}, DEFAULT_STATS);
      renderStats();
      await storageSet({ stats });
    });
  }

  async function init() {
    const data = await storageGet({
      settings: DEFAULT_SETTINGS,
      stats: DEFAULT_STATS
    });
    settings = mergeSettings(data.settings);
    stats = Object.assign({}, DEFAULT_STATS, data.stats || {});
    renderSettings();
    bindEvents();
    previewEngine.preload();

    const api = getExtApi();
    if (api && api.storage && api.storage.onChanged) {
      api.storage.onChanged.addListener((changes, areaName) => {
        if (areaName !== "local") return;
        if (changes.stats && changes.stats.newValue) {
          stats = Object.assign({}, DEFAULT_STATS, changes.stats.newValue);
          renderStats();
        }
      });
    }

    // Refresh active streak display every second while popup is open
    setInterval(renderStats, 1000);
  }

  init();
})();
