"use strict";

const assert = require("assert");
const fs = require("fs");
const path = require("path");
const vm = require("vm");
const {
  DEFAULT_SETTINGS,
  DEFAULT_STATS,
  HUSS_SEQUENCE,
  detectShortFormPlatform,
  normalizeClipUrl,
  computeNextStats,
  mergeSettings
} = require("../shared/config.js");

function runTest(name, fn) {
  try {
    fn();
    console.log(`PASS: ${name}`);
  } catch (err) {
    console.error(`FAIL: ${name}`);
    console.error(err);
    process.exitCode = 1;
  }
}

runTest("detectShortFormPlatform recognizes YouTube Shorts only", () => {
  assert.strictEqual(detectShortFormPlatform("https://www.youtube.com/shorts/abc123"), "youtube");
  assert.strictEqual(detectShortFormPlatform("https://m.youtube.com/shorts"), "youtube");
  assert.strictEqual(detectShortFormPlatform("https://www.youtube.com/watch?v=dQw4w9WgXcQ"), null);
  assert.strictEqual(detectShortFormPlatform("https://www.youtube.com/"), null);
});

runTest("detectShortFormPlatform recognizes TikTok feeds and excludes non-feed pages", () => {
  assert.strictEqual(detectShortFormPlatform("https://www.tiktok.com/foryou"), "tiktok");
  assert.strictEqual(detectShortFormPlatform("https://www.tiktok.com/@user/video/7123456"), "tiktok");
  assert.strictEqual(detectShortFormPlatform("https://www.tiktok.com/"), "tiktok");
  assert.strictEqual(detectShortFormPlatform("https://www.tiktok.com/login"), null);
  assert.strictEqual(detectShortFormPlatform("https://www.tiktok.com/upload"), null);
});

runTest("detectShortFormPlatform recognizes Instagram Reels only", () => {
  assert.strictEqual(detectShortFormPlatform("https://www.instagram.com/reels/"), "instagram");
  assert.strictEqual(detectShortFormPlatform("https://www.instagram.com/reel/CxYZ123/"), "instagram");
  assert.strictEqual(detectShortFormPlatform("https://www.instagram.com/"), null);
  assert.strictEqual(detectShortFormPlatform("https://www.instagram.com/direct/inbox/"), null);
});

runTest("detectShortFormPlatform recognizes Facebook Reels only", () => {
  assert.strictEqual(detectShortFormPlatform("https://www.facebook.com/reel/1234567890"), "facebook");
  assert.strictEqual(detectShortFormPlatform("https://www.facebook.com/reels/"), "facebook");
  assert.strictEqual(detectShortFormPlatform("https://www.facebook.com/"), null);
  assert.strictEqual(detectShortFormPlatform("https://www.facebook.com/messages"), null);
});

runTest("computeNextStats increments streak within timeout and resets after timeout", () => {
  let stats = Object.assign({}, DEFAULT_STATS);
  const t0 = 100000;

  stats = computeNextStats(stats, t0, 10);
  assert.strictEqual(stats.currentStreak, 1);
  assert.strictEqual(stats.bestStreak, 1);
  assert.strictEqual(stats.totalCount, 1);

  // Within 10s (5s later) -> streak increments
  stats = computeNextStats(stats, t0 + 5000, 10);
  assert.strictEqual(stats.currentStreak, 2);
  assert.strictEqual(stats.bestStreak, 2);
  assert.strictEqual(stats.totalCount, 2);

  // Within 10s (9s after previous) -> streak increments
  stats = computeNextStats(stats, t0 + 14000, 10);
  assert.strictEqual(stats.currentStreak, 3);
  assert.strictEqual(stats.bestStreak, 3);
  assert.strictEqual(stats.totalCount, 3);

  // After 10s timeout (15s after previous) -> currentStreak resets to 1, bestStreak preserved
  stats = computeNextStats(stats, t0 + 29000, 10);
  assert.strictEqual(stats.currentStreak, 1);
  assert.strictEqual(stats.bestStreak, 3);
  assert.strictEqual(stats.totalCount, 4);
});

runTest("mergeSettings clamps values and preserves defaults", () => {
  const merged = mergeSettings({
    volume: 5,
    cooldownMs: 10,
    language: "invalid",
    platforms: { tiktok: false }
  });
  assert.strictEqual(merged.volume, 1);
  assert.strictEqual(merged.cooldownMs, 100);
  assert.strictEqual(merged.language, DEFAULT_SETTINGS.language);
  assert.strictEqual(merged.overlapAudio, false);
  assert.strictEqual(merged.platforms.tiktok, false);
  assert.strictEqual(merged.platforms.youtube, true);
});

runTest("manifest.json and 4 audio assets integrity", () => {
  const manifestPath = path.join(__dirname, "..", "manifest.json");
  const manifest = JSON.parse(fs.readFileSync(manifestPath, "utf8"));
  assert.strictEqual(manifest.manifest_version, 3);
  assert.ok(manifest.browser_specific_settings && manifest.browser_specific_settings.gecko);

  for (const file of ["in_this_town.mp3", "Huss1.mp3", "Huss2.mp3", "Huss3.mp3"]) {
    const mp3Path = path.join(__dirname, "..", "assets", "sounds", file);
    const stat = fs.statSync(mp3Path);
    assert.ok(stat.size > 2000, `${file} should be present and non-empty`);
  }

  assert.deepStrictEqual(HUSS_SEQUENCE, ["huss1", "huss2", "huss3"]);
});

runTest("normalizeClipUrl ignores trailing slash and tracking params", () => {
  assert.strictEqual(
    normalizeClipUrl("https://www.instagram.com/reel/ABC123/?utm_source=ig_web"),
    "https://www.instagram.com/reel/ABC123"
  );
  assert.strictEqual(
    normalizeClipUrl("https://www.youtube.com/shorts/xyz789?feature=share"),
    "https://www.youtube.com/shorts/xyz789"
  );
});

runTest("HussPlatformDetector ignores scroll-up and previously seen clips", () => {
  const listeners = { window: {}, document: {} };
  const sandbox = {
    window: {
      location: { href: "https://www.youtube.com/shorts/clip1" },
      innerWidth: 1280,
      innerHeight: 720,
      addEventListener(evt, fn) { listeners.window[evt] = fn; },
      removeEventListener() {},
      setInterval() { return 1; },
      HUSS_CONFIG: require("../shared/config.js")
    },
    document: {
      documentElement: { clientWidth: 1280, clientHeight: 720 },
      querySelectorAll() { return []; },
      addEventListener(evt, fn) { listeners.document[evt] = fn; },
      removeEventListener() {}
    },
    clearInterval() {},
    Date,
    Set,
    WeakSet
  };
  sandbox.window.window = sandbox.window;
  sandbox.window.document = sandbox.document;

  const detectorCode = fs.readFileSync(path.join(__dirname, "..", "content", "detectors.js"), "utf8");
  vm.runInNewContext(detectorCode, sandbox);

  const triggers = [];
  let enters = 0;
  const detector = new sandbox.window.HussPlatformDetector({
    getSettings: () => mergeSettings(DEFAULT_SETTINGS),
    onEnterFeed: () => { enters += 1; },
    onTrigger: (platform, reason) => { triggers.push(`${platform}:${reason}`); }
  });
  detector.start();
  assert.strictEqual(enters, 1);

  // Scroll down to clip2 -> SHOULD trigger
  listeners.window.wheel({ deltaY: 120 });
  sandbox.window.location.href = "https://www.youtube.com/shorts/clip2";
  detector._checkUrlChange();
  assert.deepStrictEqual(triggers, ["youtube:url-change"]);

  // Scroll UP back to clip1 (already seen + upward scroll) -> MUST NOT trigger
  listeners.window.wheel({ deltaY: -120 });
  sandbox.window.location.href = "https://www.youtube.com/shorts/clip1";
  detector._checkUrlChange();
  assert.deepStrictEqual(triggers, ["youtube:url-change"]);

  // Scroll DOWN back to clip2 (already seen!) -> MUST NOT trigger even if video reloads new blob src
  listeners.window.wheel({ deltaY: 120 });
  sandbox.window.location.href = "https://www.youtube.com/shorts/clip2";
  detector._checkUrlChange();
  listeners.document.play({
    target: {
      tagName: "VIDEO",
      currentSrc: "blob:https://www.youtube.com/new-reloaded-blob",
      getBoundingClientRect: () => ({ left: 200, top: 0, right: 600, bottom: 720, width: 400, height: 720 })
    }
  });
  assert.deepStrictEqual(triggers, ["youtube:url-change"]);

  // Scroll DOWN to clip3 (new unseen clip!) -> SHOULD trigger
  listeners.window.wheel({ deltaY: 120 });
  sandbox.window.location.href = "https://www.youtube.com/shorts/clip3";
  detector._checkUrlChange();
  assert.deepStrictEqual(triggers, ["youtube:url-change", "youtube:url-change"]);
});

runTest("HussPlatformDetector triggers on TikTok For You via IntersectionObserver without URL change", () => {
  const listeners = { window: {}, document: {} };
  let ioCallback = null;
  const video1 = {
    tagName: "VIDEO",
    currentSrc: "blob:https://www.tiktok.com/v1",
    getBoundingClientRect: () => ({ left: 400, top: 0, right: 800, bottom: 720, width: 400, height: 720 })
  };
  const video2Offscreen = {
    tagName: "VIDEO",
    currentSrc: "blob:https://www.tiktok.com/v2",
    getBoundingClientRect: () => ({ left: 400, top: 680, right: 800, bottom: 1400, width: 400, height: 720 })
  };

  class MockIO {
    constructor(cb) { ioCallback = cb; }
    observe() {}
    disconnect() {}
  }

  const sandbox = {
    window: {
      location: { href: "https://www.tiktok.com/foryou" },
      innerWidth: 1280,
      innerHeight: 720,
      addEventListener(evt, fn) { listeners.window[evt] = fn; },
      removeEventListener() {},
      setInterval() { return 1; },
      HUSS_CONFIG: require("../shared/config.js")
    },
    document: {
      documentElement: { clientWidth: 1280, clientHeight: 720 },
      body: {},
      querySelectorAll() { return [video1, video2Offscreen]; },
      addEventListener(evt, fn) { listeners.document[evt] = fn; },
      removeEventListener() {}
    },
    IntersectionObserver: MockIO,
    clearInterval() {},
    Date,
    Set,
    WeakSet
  };
  sandbox.window.window = sandbox.window;
  sandbox.window.document = sandbox.document;

  const detectorCode = fs.readFileSync(path.join(__dirname, "..", "content", "detectors.js"), "utf8");
  vm.runInNewContext(detectorCode, sandbox);

  const triggers = [];
  const detector = new sandbox.window.HussPlatformDetector({
    getSettings: () => mergeSettings(DEFAULT_SETTINGS),
    onEnterFeed: () => {},
    onTrigger: (platform, reason) => { triggers.push(`${platform}:${reason}`); }
  });
  detector.start();

  // User scrolls down on TikTok For You
  listeners.window.wheel({ deltaY: 100 });
  // Play event fires while video2 is still offscreen -> ignored by _onVideoPlay
  listeners.document.play({ target: video2Offscreen });
  assert.deepStrictEqual(triggers, []);

  // Smooth scroll finishes and IntersectionObserver sees video2 >= 55% -> triggers!
  ioCallback([{ target: video2Offscreen, isIntersecting: true, intersectionRatio: 0.85 }]);
  assert.deepStrictEqual(triggers, ["tiktok:video-visible"]);

  // User scrolls UP back to video1 -> MUST NOT trigger
  listeners.window.wheel({ deltaY: -100 });
  ioCallback([{ target: video1, isIntersecting: true, intersectionRatio: 0.9 }]);
  assert.deepStrictEqual(triggers, ["tiktok:video-visible"]);
});

runTest("detectShortFormPlatform recognizes Chess.com and excludes login/settings", () => {
  assert.strictEqual(detectShortFormPlatform("https://www.chess.com/play/online"), "chess");
  assert.strictEqual(detectShortFormPlatform("https://www.chess.com/puzzles/rated"), "chess");
  assert.strictEqual(detectShortFormPlatform("https://www.chess.com/login"), null);
  assert.strictEqual(detectShortFormPlatform("https://www.chess.com/settings"), null);
});

runTest("HussPlatformDetector triggers on Chess.com move signature change and ignores ArrowLeft backstep", () => {
  const listeners = { window: {}, document: {} };
  let moveSig = "hl:square-52,square-54|sel:e4|cnt:1";

  const sandbox = {
    window: {
      location: { href: "https://www.chess.com/play/online" },
      innerWidth: 1280,
      innerHeight: 720,
      addEventListener(evt, fn) { listeners.window[evt] = fn; },
      removeEventListener() {},
      setInterval() { return 1; },
      HUSS_CONFIG: require("../shared/config.js")
    },
    document: {
      documentElement: { clientWidth: 1280, clientHeight: 720 },
      body: {},
      querySelectorAll(sel) {
        if (sel.includes(".highlight")) return [{ className: moveSig.split("|")[0] }];
        if (sel.includes(".node")) return new Array(Number(moveSig.split("cnt:")[1]));
        return [];
      },
      querySelector() { return { textContent: moveSig.split("|")[1] }; },
      addEventListener(evt, fn) { listeners.document[evt] = fn; },
      removeEventListener() {}
    },
    clearInterval() {},
    Date,
    Set,
    WeakSet
  };
  sandbox.window.window = sandbox.window;
  sandbox.window.document = sandbox.document;

  const detectorCode = fs.readFileSync(path.join(__dirname, "..", "content", "detectors.js"), "utf8");
  vm.runInNewContext(detectorCode, sandbox);

  const triggers = [];
  const detector = new sandbox.window.HussPlatformDetector({
    getSettings: () => mergeSettings(DEFAULT_SETTINGS),
    onEnterFeed: () => {},
    onTrigger: (platform, reason) => { triggers.push(`${platform}:${reason}`); }
  });
  detector.start();
  // Seed initial board signature
  detector._evaluateChessMove();
  assert.deepStrictEqual(triggers, []);

  // Opponent or player makes a move -> board signature changes -> SHOULD trigger
  moveSig = "hl:square-57,square-55|sel:e5|cnt:2";
  detector._evaluateChessMove();
  assert.deepStrictEqual(triggers, ["chess:chess-move"]);

  // Stepping back with ArrowLeft -> MUST NOT trigger
  listeners.window.keydown({ key: "ArrowLeft" });
  moveSig = "hl:square-52,square-54|sel:e4|cnt:1";
  detector._evaluateChessMove();
  assert.deepStrictEqual(triggers, ["chess:chess-move"]);
});
