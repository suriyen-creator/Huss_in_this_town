(function (root) {
  "use strict";

  const DOWN_KEYS = new Set(["ArrowDown", "PageDown", "j", "J"]);
  const UP_KEYS = new Set(["ArrowUp", "PageUp", "k", "K"]);
  const PREV_BTN_REGEX = /(prev|previous|up|back|navigation-button-up|ก่อนหน้า|ย้อนกลับ)/i;

  function isUrlPerClipFeed(urlString) {
    try {
      const p = new URL(urlString);
      const path = p.pathname.toLowerCase();
      return (
        /^\/shorts\/[^/]+/.test(path) ||
        /^\/reels?\/[^/]+/.test(path) ||
        /^\/@[^/]+\/video\/\d+/.test(path)
      );
    } catch (_err) {
      return false;
    }
  }

  function isElementVisibleInViewport(el) {
    if (!el || typeof el.getBoundingClientRect !== "function") return false;
    const rect = el.getBoundingClientRect();
    if (rect.width < 120 || rect.height < 120) return false;
    const vw = window.innerWidth || document.documentElement.clientWidth;
    const vh = window.innerHeight || document.documentElement.clientHeight;

    const ix = Math.max(0, Math.min(rect.right, vw) - Math.max(rect.left, 0));
    const iy = Math.max(0, Math.min(rect.bottom, vh) - Math.max(rect.top, 0));
    const visibleArea = ix * iy;
    const totalArea = rect.width * rect.height;
    return totalArea > 0 && visibleArea / totalArea >= 0.45;
  }

  class HussPlatformDetector {
    constructor({ getSettings, onEnterFeed, onTrigger }) {
      this.getSettings = getSettings;
      this.onEnterFeed = onEnterFeed;
      this.onTrigger = onTrigger;

      this.lastUrl = window.location.href;
      this.lastDirection = "down";
      this.lastDownAt = 0;
      this.lastUpAt = 0;
      this.lastPointerAt = 0;
      this.lastUrlTriggerAt = 0;

      this.lastVideoEl = null;
      this.lastVideoSrc = "";
      this.seenUrls = new Set();
      this.seenVideoEls = new WeakSet();
      this.seenVideoSrcs = new Set();

      this.touchStartY = null;
      this.urlInterval = null;
      this.intersectionObserver = null;
      this.mutationObserver = null;

      this._onWheel = this._onWheel.bind(this);
      this._onKeyDown = this._onKeyDown.bind(this);
      this._onTouchStart = this._onTouchStart.bind(this);
      this._onTouchEnd = this._onTouchEnd.bind(this);
      this._onPointerDown = this._onPointerDown.bind(this);
      this._onVideoPlay = this._onVideoPlay.bind(this);
      this._checkUrlChange = this._checkUrlChange.bind(this);
    }

    start() {
      // Seed initial clip so scrolling back up to it never triggers
      const initialNorm = root.HUSS_CONFIG.normalizeClipUrl(this.lastUrl);
      if (initialNorm) {
        this.seenUrls.add(initialNorm);
      }
      this._markVisibleVideosAsSeen();

      window.addEventListener("wheel", this._onWheel, { capture: true, passive: true });
      window.addEventListener("keydown", this._onKeyDown, { capture: true, passive: true });
      window.addEventListener("touchstart", this._onTouchStart, { capture: true, passive: true });
      window.addEventListener("touchend", this._onTouchEnd, { capture: true, passive: true });
      window.addEventListener("pointerdown", this._onPointerDown, { capture: true, passive: true });

      document.addEventListener("play", this._onVideoPlay, true);
      document.addEventListener("playing", this._onVideoPlay, true);

      window.addEventListener("popstate", this._checkUrlChange);
      window.addEventListener("hashchange", this._checkUrlChange);
      document.addEventListener("yt-navigate-finish", this._checkUrlChange);

      this.urlInterval = window.setInterval(this._checkUrlChange, 200);
      this._setupVideoObservers();

      const initialPlatform = this._activePlatformForCurrentPage();
      if (initialPlatform && typeof this.onEnterFeed === "function") {
        this.onEnterFeed(initialPlatform);
      }
    }

    stop() {
      window.removeEventListener("wheel", this._onWheel, true);
      window.removeEventListener("keydown", this._onKeyDown, true);
      window.removeEventListener("touchstart", this._onTouchStart, true);
      window.removeEventListener("touchend", this._onTouchEnd, true);
      window.removeEventListener("pointerdown", this._onPointerDown, true);

      document.removeEventListener("play", this._onVideoPlay, true);
      document.removeEventListener("playing", this._onVideoPlay, true);

      window.removeEventListener("popstate", this._checkUrlChange);
      window.removeEventListener("hashchange", this._checkUrlChange);
      document.removeEventListener("yt-navigate-finish", this._checkUrlChange);

      if (this.urlInterval) {
        clearInterval(this.urlInterval);
        this.urlInterval = null;
      }
      if (this.intersectionObserver) {
        this.intersectionObserver.disconnect();
        this.intersectionObserver = null;
      }
      if (this.mutationObserver) {
        this.mutationObserver.disconnect();
        this.mutationObserver = null;
      }
    }

    _setupVideoObservers() {
      if (typeof IntersectionObserver !== "function") return;

      this.intersectionObserver = new IntersectionObserver(
        (entries) => {
          for (const entry of entries) {
            if (entry.isIntersecting && entry.intersectionRatio >= 0.55) {
              this._handleVisibleVideoCandidate(entry.target, "video-visible");
            }
          }
        },
        { threshold: [0.55] }
      );

      if (typeof document.querySelectorAll === "function") {
        for (const video of document.querySelectorAll("video")) {
          this.intersectionObserver.observe(video);
        }
      }

      if (typeof MutationObserver === "function" && document.body) {
        this.mutationObserver = new MutationObserver((mutations) => {
          if (!this.intersectionObserver) return;
          for (const m of mutations) {
            for (const node of m.addedNodes) {
              if (!node || node.nodeType !== 1) continue;
              if (node.tagName === "VIDEO") {
                this.intersectionObserver.observe(node);
              } else if (typeof node.querySelectorAll === "function") {
                for (const v of node.querySelectorAll("video")) {
                  this.intersectionObserver.observe(v);
                }
              }
            }
          }
        });
        this.mutationObserver.observe(document.body, { childList: true, subtree: true });
      }
    }

    _markVisibleVideosAsSeen() {
      if (typeof document.querySelectorAll !== "function") return;
      const videos = document.querySelectorAll("video");
      for (const video of videos) {
        if (isElementVisibleInViewport(video)) {
          this.seenVideoEls.add(video);
          const src = video.currentSrc || video.src || "";
          if (src) this.seenVideoSrcs.add(src);
        }
      }
    }

    _activePlatformForCurrentPage() {
      const settings = this.getSettings();
      if (!settings.enabled) return null;
      const platform = root.HUSS_CONFIG.detectShortFormPlatform(window.location.href);
      if (!platform) return null;
      if (!settings.platforms || !settings.platforms[platform]) return null;
      return platform;
    }

    _isRecentUpwardScroll(now) {
      return (
        this.lastDirection === "up" &&
        now - this.lastUpAt <= 2200 &&
        this.lastUpAt >= this.lastDownAt
      );
    }

    _onWheel(e) {
      if (Math.abs(e.deltaY) < 4) return;

      if (e.deltaY < 0) {
        this.lastDirection = "up";
        this.lastUpAt = Date.now();
        return;
      }

      this.lastDirection = "down";
      this.lastDownAt = Date.now();

      const settings = this.getSettings();
      if (settings.triggerMode === "scroll" && e.deltaY >= 16) {
        const platform = this._activePlatformForCurrentPage();
        if (platform) {
          this.onTrigger(platform, "scroll-wheel");
        }
      }
    }

    _onKeyDown(e) {
      const target = e.target;
      if (target && (target.tagName === "INPUT" || target.tagName === "TEXTAREA" || target.isContentEditable)) {
        return;
      }

      if (UP_KEYS.has(e.key)) {
        this.lastDirection = "up";
        this.lastUpAt = Date.now();
        return;
      }

      if (!DOWN_KEYS.has(e.key)) return;

      this.lastDirection = "down";
      this.lastDownAt = Date.now();

      const settings = this.getSettings();
      if (settings.triggerMode === "scroll") {
        const platform = this._activePlatformForCurrentPage();
        if (platform) {
          this.onTrigger(platform, "scroll-key");
        }
      }
    }

    _onTouchStart(e) {
      if (e.touches && e.touches.length > 0) {
        this.touchStartY = e.touches[0].clientY;
      }
    }

    _onTouchEnd(e) {
      if (this.touchStartY === null) return;
      const endY = e.changedTouches && e.changedTouches.length > 0 ? e.changedTouches[0].clientY : this.touchStartY;
      const swipeUpDistance = this.touchStartY - endY; // positive = swiped finger UP -> moving DOWN to next clip
      this.touchStartY = null;

      if (swipeUpDistance <= -30) {
        this.lastDirection = "up";
        this.lastUpAt = Date.now();
        return;
      }

      if (swipeUpDistance >= 30) {
        this.lastDirection = "down";
        this.lastDownAt = Date.now();

        const settings = this.getSettings();
        if (settings.triggerMode === "scroll" && swipeUpDistance >= 35) {
          const platform = this._activePlatformForCurrentPage();
          if (platform) {
            this.onTrigger(platform, "scroll-touch");
          }
        }
      }
    }

    _onPointerDown(e) {
      const btn = e.target && typeof e.target.closest === "function"
        ? e.target.closest("button, [role='button'], #navigation-button-up")
        : null;
      if (btn) {
        const upWrap = typeof btn.closest === "function" ? btn.closest("#navigation-button-up") : null;
        const hint = `${btn.id || ""} ${btn.getAttribute("aria-label") || ""} ${btn.getAttribute("title") || ""}`;
        if (upWrap || PREV_BTN_REGEX.test(hint)) {
          this.lastDirection = "up";
          this.lastUpAt = Date.now();
          return;
        }
      }
      this.lastPointerAt = Date.now();
    }

    _checkUrlChange() {
      const currentUrl = window.location.href;
      if (currentUrl === this.lastUrl) return;

      const prevPlatform = root.HUSS_CONFIG.detectShortFormPlatform(this.lastUrl);
      const nextPlatform = root.HUSS_CONFIG.detectShortFormPlatform(currentUrl);
      this.lastUrl = currentUrl;

      const settings = this.getSettings();
      if (!settings.enabled || !nextPlatform || !settings.platforms || !settings.platforms[nextPlatform]) {
        return;
      }

      const normUrl = root.HUSS_CONFIG.normalizeClipUrl(currentUrl);
      const isNewUnseenClip = normUrl ? !this.seenUrls.has(normUrl) : true;
      if (normUrl) {
        this.seenUrls.add(normUrl);
      }

      // Entered a short-form feed from a non-feed page -> play intro
      if (prevPlatform !== nextPlatform) {
        if (typeof this.onEnterFeed === "function") {
          this.onEnterFeed(nextPlatform);
        }
        return;
      }

      if (settings.triggerMode !== "clip") return;

      const now = Date.now();
      if (!isNewUnseenClip || this._isRecentUpwardScroll(now)) {
        // Record URL transition time so delayed video play/observer does not fire for an already-seen clip
        this.lastUrlTriggerAt = now;
        return;
      }

      this.lastUrlTriggerAt = now;
      this.onTrigger(nextPlatform, "url-change");
    }

    _hasSeenVideo(video, currentSrc) {
      if (video === this.lastVideoEl && currentSrc === this.lastVideoSrc) {
        return true;
      }
      if (currentSrc) {
        return this.seenVideoSrcs.has(currentSrc);
      }
      return this.seenVideoEls.has(video);
    }

    _markVideoAsSeen(video, currentSrc) {
      this.lastVideoEl = video;
      this.lastVideoSrc = currentSrc;
      this.seenVideoEls.add(video);
      if (currentSrc) {
        this.seenVideoSrcs.add(currentSrc);
      }
    }

    _handleVisibleVideoCandidate(video, reason) {
      if (!video || video.tagName !== "VIDEO") return;

      const settings = this.getSettings();
      if (!settings.enabled || settings.triggerMode !== "clip") return;

      const platform = this._activePlatformForCurrentPage();
      if (!platform) return;

      const currentSrc = video.currentSrc || video.src || "";
      const alreadySeen = this._hasSeenVideo(video, currentSrc);
      this._markVideoAsSeen(video, currentSrc);

      if (alreadySeen) {
        return;
      }

      // On URL-per-clip feeds (YouTube Shorts, IG/FB Reels), clip transitions are tracked by URL
      if (isUrlPerClipFeed(window.location.href)) {
        return;
      }

      const now = Date.now();
      if (this._isRecentUpwardScroll(now)) {
        return;
      }

      const latestForwardAt = Math.max(this.lastDownAt, this.lastPointerAt);
      const interactedForwardRecently = now - latestForwardAt <= 3500;
      const notAlreadyHandledByUrl =
        latestForwardAt > this.lastUrlTriggerAt && now - this.lastUrlTriggerAt > 400;

      if (interactedForwardRecently && notAlreadyHandledByUrl) {
        this.onTrigger(platform, reason);
      }
    }

    _onVideoPlay(e) {
      const video = e.target;
      if (!video || video.tagName !== "VIDEO") return;
      if (!isElementVisibleInViewport(video)) {
        return;
      }
      this._handleVisibleVideoCandidate(video, "video-switch");
    }
  }

  root.HussPlatformDetector = HussPlatformDetector;
})(window);
