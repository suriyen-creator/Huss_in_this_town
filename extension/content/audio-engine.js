(function (root) {
  "use strict";

  const SEQUENCE = (root.HUSS_CONFIG && root.HUSS_CONFIG.HUSS_SEQUENCE) || ["huss1", "huss2", "huss3"];

  class HussAudioEngine {
    constructor() {
      this.ctx = null;
      this.buffers = {};
      this.decodingPromises = {};
      this.activeSource = null;
      this.lastPlayTime = 0;
      this.sequenceIndex = 0;
      this.onUnlockCallback = null;
      this._bindUnlockListeners();
    }

    setOnUnlockCallback(fn) {
      this.onUnlockCallback = fn;
    }

    _bindUnlockListeners() {
      const unlock = (e) => {
        this._ensureContext();
        if (!this.ctx) return;
        if (this.ctx.state === "suspended") {
          this.ctx.resume().then(() => {
            if (this.ctx && this.ctx.state === "running" && this.onUnlockCallback) {
              const cb = this.onUnlockCallback;
              this.onUnlockCallback = null;
              cb(e);
            }
          }).catch(() => {});
        } else if (this.ctx.state === "running" && this.onUnlockCallback) {
          const cb = this.onUnlockCallback;
          this.onUnlockCallback = null;
          cb(e);
        }
      };

      const events = ["wheel", "keydown", "pointerdown", "touchstart", "click"];
      for (const evt of events) {
        window.addEventListener(evt, unlock, { capture: true, passive: true });
      }
    }

    _ensureContext() {
      if (!this.ctx) {
        const AudioCtx = window.AudioContext || window.webkitAudioContext;
        if (!AudioCtx) return null;
        this.ctx = new AudioCtx();
      }
      return this.ctx;
    }

    _base64ToArrayBuffer(base64) {
      const binaryStr = atob(base64);
      const len = binaryStr.length;
      const bytes = new Uint8Array(len);
      for (let i = 0; i < len; i++) {
        bytes[i] = binaryStr.charCodeAt(i);
      }
      return bytes.buffer;
    }

    async preloadKey(key) {
      if (this.buffers[key]) return this.buffers[key];
      if (this.decodingPromises[key]) return this.decodingPromises[key];

      const ctx = this._ensureContext();
      const assets = root.HUSS_AUDIO_ASSETS || {};
      const base64 = assets[key];
      if (!ctx || !base64) return null;

      this.decodingPromises[key] = (async () => {
        try {
          const arrayBuffer = this._base64ToArrayBuffer(base64);
          this.buffers[key] = await ctx.decodeAudioData(arrayBuffer);
          return this.buffers[key];
        } catch (err) {
          console.warn(`[HUSS] Audio decode failed for ${key}:`, err);
          return null;
        } finally {
          delete this.decodingPromises[key];
        }
      })();

      return this.decodingPromises[key];
    }

    async preload() {
      const assets = root.HUSS_AUDIO_ASSETS || {};
      await Promise.all(Object.keys(assets).map((key) => this.preloadKey(key)));
    }

    stopCurrent() {
      if (this.activeSource) {
        try {
          this.activeSource.stop();
          this.activeSource.disconnect();
        } catch (_err) {
          // Ignore already stopped source
        }
        this.activeSource = null;
      }
    }

    resetSequence() {
      this.sequenceIndex = 0;
    }

    /**
     * Play a specific sound key ("intro", "huss1", "huss2", "huss3").
     * Returns true if playback started.
     */
    async playKey(key, { volume = 0.85, overlapAudio = false, cooldownMs = 350, ignoreCooldown = false } = {}) {
      const now = performance.now();
      if (!ignoreCooldown && now - this.lastPlayTime < cooldownMs) {
        return false;
      }

      const ctx = this._ensureContext();
      if (!ctx) return false;

      if (ctx.state === "suspended") {
        try {
          await ctx.resume();
        } catch (_err) {
          return false;
        }
      }

      if (ctx.state !== "running") {
        return false;
      }

      const buffer = await this.preloadKey(key);
      if (!buffer) return false;

      if (!overlapAudio) {
        this.stopCurrent();
      }

      const source = ctx.createBufferSource();
      source.buffer = buffer;

      const gainNode = ctx.createGain();
      gainNode.gain.value = Math.min(1, Math.max(0, Number(volume)));

      source.connect(gainNode);
      gainNode.connect(ctx.destination);

      source.onended = () => {
        if (this.activeSource === source) {
          this.activeSource = null;
        }
      };

      this.activeSource = source;
      this.lastPlayTime = performance.now();
      source.start(0);
      return true;
    }

    /**
     * Play the next HUSS sound in sequence: huss1 -> huss2 -> huss3 -> huss1...
     */
    async playNextHuss(options = {}) {
      const key = SEQUENCE[this.sequenceIndex % SEQUENCE.length];
      const played = await this.playKey(key, options);
      if (played) {
        this.sequenceIndex = (this.sequenceIndex + 1) % SEQUENCE.length;
      }
      return { played, key };
    }

    /**
     * Play the intro sound (in_this_town.mp3).
     */
    async playIntro(options = {}) {
      return this.playKey("intro", Object.assign({}, options, { ignoreCooldown: true }));
    }
  }

  root.HussAudioEngine = HussAudioEngine;
})(window);
