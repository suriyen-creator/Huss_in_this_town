(function (root) {
  "use strict";

  const DEFAULT_SETTINGS = {
    enabled: true,
    volume: 0.85,
    triggerMode: "clip", // "clip" | "scroll"
    overlapAudio: false, // false = Stop & Replay
    playIntro: true, // play in_this_town.mp3 when entering feed before scrolling
    cooldownMs: 350,
    showComboHud: true,
    streakTimeoutSec: 12,
    language: "both", // "both" | "th" | "en"
    platforms: {
      tiktok: true,
      youtube: true,
      instagram: true,
      facebook: true,
      chess: true
    }
  };

  const HUSS_SEQUENCE = ["huss1", "huss2", "huss3"];

  const DEFAULT_STATS = {
    currentStreak: 0,
    bestStreak: 0,
    totalCount: 0,
    lastHussTimestamp: 0
  };

  const TIKTOK_EXCLUDED_PATHS = ["/login", "/signup", "/upload", "/messages", "/settings", "/feedback", "/legal"];

  /**
   * Detect which supported short-form video platform a URL belongs to.
   * Returns "tiktok" | "youtube" | "instagram" | "facebook" | null.
   */
  function detectShortFormPlatform(urlString) {
    if (!urlString) return null;
    let parsed;
    try {
      parsed = new URL(urlString);
    } catch (_err) {
      return null;
    }

    const host = parsed.hostname.toLowerCase();
    const path = parsed.pathname.toLowerCase();

    if (host === "youtube.com" || host.endsWith(".youtube.com")) {
      if (path === "/shorts" || path.startsWith("/shorts/")) {
        return "youtube";
      }
      return null;
    }

    if (host === "tiktok.com" || host.endsWith(".tiktok.com")) {
      for (const excluded of TIKTOK_EXCLUDED_PATHS) {
        if (path === excluded || path.startsWith(excluded + "/")) {
          return null;
        }
      }
      return "tiktok";
    }

    if (host === "instagram.com" || host.endsWith(".instagram.com")) {
      if (/^\/reels?(\/|$)/.test(path)) {
        return "instagram";
      }
      return null;
    }

    if (host === "facebook.com" || host.endsWith(".facebook.com")) {
      if (/^\/reels?(\/|$)/.test(path)) {
        return "facebook";
      }
      return null;
    }

    if (host === "chess.com" || host.endsWith(".chess.com")) {
      if (path.startsWith("/login") || path.startsWith("/register") || path.startsWith("/settings")) {
        return null;
      }
      return "chess";
    }

    return null;
  }

  /**
   * Normalize a clip URL so minor query/trailing-slash differences identify the same clip.
   */
  function normalizeClipUrl(urlString) {
    if (!urlString) return "";
    try {
      const parsed = new URL(urlString);
      const cleanPath = parsed.pathname.replace(/\/+$/, "") || "/";
      const vParam = parsed.searchParams.get("v");
      if (vParam && cleanPath === "/watch") {
        return `${parsed.origin}${cleanPath}?v=${vParam}`;
      }
      return `${parsed.origin}${cleanPath}`;
    } catch (_err) {
      return String(urlString);
    }
  }

  /**
   * Compute next combo streak state given current stats, current timestamp, and timeout.
   */
  function computeNextStats(stats, nowMs, streakTimeoutSec) {
    const safeStats = Object.assign({}, DEFAULT_STATS, stats || {});
    const timeoutMs = Math.max(2, Number(streakTimeoutSec) || 12) * 1000;
    const withinStreak =
      safeStats.lastHussTimestamp > 0 &&
      nowMs - safeStats.lastHussTimestamp <= timeoutMs;

    const nextStreak = withinStreak ? safeStats.currentStreak + 1 : 1;
    const nextBest = Math.max(safeStats.bestStreak || 0, nextStreak);
    const nextTotal = (safeStats.totalCount || 0) + 1;

    return {
      currentStreak: nextStreak,
      bestStreak: nextBest,
      totalCount: nextTotal,
      lastHussTimestamp: nowMs
    };
  }

  /**
   * Merge stored settings with defaults safely.
   */
  function mergeSettings(raw) {
    const src = raw && typeof raw === "object" ? raw : {};
    return {
      enabled: typeof src.enabled === "boolean" ? src.enabled : DEFAULT_SETTINGS.enabled,
      volume: typeof src.volume === "number" ? Math.min(1, Math.max(0, src.volume)) : DEFAULT_SETTINGS.volume,
      triggerMode: src.triggerMode === "scroll" ? "scroll" : "clip",
      overlapAudio: typeof src.overlapAudio === "boolean" ? src.overlapAudio : DEFAULT_SETTINGS.overlapAudio,
      playIntro: typeof src.playIntro === "boolean" ? src.playIntro : DEFAULT_SETTINGS.playIntro,
      cooldownMs: typeof src.cooldownMs === "number" ? Math.min(3000, Math.max(100, src.cooldownMs)) : DEFAULT_SETTINGS.cooldownMs,
      showComboHud: typeof src.showComboHud === "boolean" ? src.showComboHud : DEFAULT_SETTINGS.showComboHud,
      streakTimeoutSec: typeof src.streakTimeoutSec === "number" ? Math.min(60, Math.max(3, src.streakTimeoutSec)) : DEFAULT_SETTINGS.streakTimeoutSec,
      language: ["both", "th", "en"].includes(src.language) ? src.language : DEFAULT_SETTINGS.language,
      platforms: Object.assign({}, DEFAULT_SETTINGS.platforms, src.platforms || {})
    };
  }

  function getExtApi() {
    if (typeof browser !== "undefined" && browser && browser.storage) {
      return browser;
    }
    if (typeof chrome !== "undefined" && chrome && chrome.storage) {
      return chrome;
    }
    return null;
  }

  function storageGet(keys) {
    const api = getExtApi();
    if (!api) return Promise.resolve({});
    return new Promise((resolve) => {
      try {
        const result = api.storage.local.get(keys, (items) => {
          resolve(items || {});
        });
        if (result && typeof result.then === "function") {
          result.then((items) => resolve(items || {})).catch(() => resolve({}));
        }
      } catch (_err) {
        resolve({});
      }
    });
  }

  function storageSet(obj) {
    const api = getExtApi();
    if (!api) return Promise.resolve();
    return new Promise((resolve) => {
      try {
        const result = api.storage.local.set(obj, () => resolve());
        if (result && typeof result.then === "function") {
          result.then(() => resolve()).catch(() => resolve());
        }
      } catch (_err) {
        resolve();
      }
    });
  }

  const exported = {
    DEFAULT_SETTINGS,
    DEFAULT_STATS,
    HUSS_SEQUENCE,
    detectShortFormPlatform,
    normalizeClipUrl,
    computeNextStats,
    mergeSettings,
    getExtApi,
    storageGet,
    storageSet
  };

  if (typeof module !== "undefined" && module.exports) {
    module.exports = exported;
  } else {
    root.HUSS_CONFIG = exported;
  }
})(typeof window !== "undefined" ? window : globalThis);
