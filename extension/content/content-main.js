(function (root) {
  "use strict";

  const {
    DEFAULT_SETTINGS,
    DEFAULT_STATS,
    mergeSettings,
    computeNextStats,
    getExtApi,
    storageGet,
    storageSet
  } = root.HUSS_CONFIG;

  let currentSettings = mergeSettings(DEFAULT_SETTINGS);
  let currentStats = Object.assign({}, DEFAULT_STATS);
  let hasStartedScrolling = false;
  let introPlayedForSession = false;

  const audioEngine = new root.HussAudioEngine();
  const comboHud = new root.HussComboHud();

  async function init() {
    const data = await storageGet({
      settings: DEFAULT_SETTINGS,
      stats: DEFAULT_STATS
    });

    currentSettings = mergeSettings(data.settings);
    currentStats = Object.assign({}, DEFAULT_STATS, data.stats || {});

    // Pre-decode all 4 audio tracks silently in the background
    audioEngine.preload();

    const api = getExtApi();
    if (api && api.storage && api.storage.onChanged) {
      api.storage.onChanged.addListener((changes, areaName) => {
        if (areaName !== "local") return;
        if (changes.settings) {
          currentSettings = mergeSettings(changes.settings.newValue);
          if (!currentSettings.enabled || !currentSettings.showComboHud) {
            comboHud.hide();
          }
        }
        if (changes.stats && changes.stats.newValue) {
          currentStats = Object.assign({}, DEFAULT_STATS, changes.stats.newValue);
        }
      });
    }

    const detector = new root.HussPlatformDetector({
      getSettings: () => currentSettings,
      onEnterFeed: handleEnterFeed,
      onTrigger: handleTrigger
    });
    detector.start();
  }

  async function tryPlayIntro() {
    if (!currentSettings.enabled || !currentSettings.playIntro) return;
    if (hasStartedScrolling || introPlayedForSession) return;

    const played = await audioEngine.playIntro({
      volume: currentSettings.volume,
      overlapAudio: currentSettings.overlapAudio
    });

    if (played) {
      introPlayedForSession = true;
    } else {
      // Browser blocked autoplay before user gesture; play on first non-scroll gesture if still idle
      audioEngine.setOnUnlockCallback((evt) => {
        if (hasStartedScrolling || introPlayedForSession) return;
        if (evt && evt.type === "wheel") return;
        tryPlayIntro();
      });
    }
  }

  function handleEnterFeed(_platform) {
    hasStartedScrolling = false;
    introPlayedForSession = false;
    audioEngine.resetSequence();
    tryPlayIntro();
  }

  async function handleTrigger(_platform, _reason) {
    if (!currentSettings.enabled) return;

    hasStartedScrolling = true;
    audioEngine.setOnUnlockCallback(null);

    const { played } = await audioEngine.playNextHuss({
      volume: currentSettings.volume,
      overlapAudio: currentSettings.overlapAudio,
      cooldownMs: currentSettings.cooldownMs
    });

    if (!played) return;

    const nowMs = Date.now();
    currentStats = computeNextStats(
      currentStats,
      nowMs,
      currentSettings.streakTimeoutSec
    );

    if (currentSettings.showComboHud) {
      comboHud.show(
        currentStats,
        currentSettings.streakTimeoutSec,
        currentSettings.language
      );
    }

    storageSet({ stats: currentStats });
  }

  init();
})(window);
