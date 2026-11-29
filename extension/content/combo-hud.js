(function (root) {
  "use strict";

  class HussComboHud {
    constructor() {
      this.host = null;
      this.shadow = null;
      this.card = null;
      this.centerPopEl = null;
      this.badgeEl = null;
      this.countEl = null;
      this.metaEl = null;
      this.barFillEl = null;
      this.hideTimer = null;
      this.centerHideTimer = null;
      this.barAnim = null;
    }

    _ensureMounted() {
      if (this.host && document.body && document.body.contains(this.host)) {
        return true;
      }
      if (!document.body) return false;

      const existing = document.getElementById("huss-combo-hud-host");
      if (existing) existing.remove();

      const host = document.createElement("div");
      host.id = "huss-combo-hud-host";
      host.style.cssText = [
        "position: fixed",
        "inset: 0",
        "z-index: 2147483647",
        "pointer-events: none",
        "user-select: none"
      ].join(";");

      const shadow = host.attachShadow({ mode: "open" });

      const style = document.createElement("style");
      style.textContent = `
        .huss-center-pop {
          position: fixed;
          inset: 0;
          display: flex;
          align-items: center;
          justify-content: center;
          pointer-events: none;
          opacity: 0;
        }
        .huss-center-pop.active {
          animation: hussCenterPop 0.5s cubic-bezier(0.22, 1, 0.36, 1) forwards;
        }
        .huss-center-text {
          font-family: Impact, "Arial Black", "Segoe UI", system-ui, sans-serif;
          font-size: clamp(72px, 13vw, 140px);
          font-weight: 900;
          letter-spacing: 5px;
          line-height: 1;
          background: linear-gradient(180deg, #fff275 0%, #ff8c2b 48%, #ff2a5f 100%);
          -webkit-background-clip: text;
          -webkit-text-fill-color: transparent;
          filter: drop-shadow(0 6px 18px rgba(0, 0, 0, 0.85)) drop-shadow(0 0 28px rgba(255, 81, 47, 0.75));
          -webkit-text-stroke: 2px rgba(20, 10, 15, 0.75);
        }
        @keyframes hussCenterPop {
          0% {
            opacity: 0;
            transform: scale(0.45) rotate(-5deg);
          }
          24% {
            opacity: 1;
            transform: scale(1.16) rotate(2deg);
          }
          68% {
            opacity: 1;
            transform: scale(1.0) rotate(0deg);
          }
          100% {
            opacity: 0;
            transform: scale(1.14);
          }
        }
        .huss-card {
          position: fixed;
          top: 76px;
          right: 20px;
          font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, "Noto Sans Thai", sans-serif;
          background: linear-gradient(135deg, rgba(20, 20, 26, 0.92), rgba(38, 16, 28, 0.94));
          color: #ffffff;
          border: 1.5px solid rgba(255, 94, 58, 0.7);
          border-radius: 14px;
          padding: 10px 16px 12px;
          min-width: 155px;
          box-shadow: 0 10px 28px rgba(0, 0, 0, 0.45), 0 0 18px rgba(255, 81, 47, 0.35);
          backdrop-filter: blur(8px);
          opacity: 0;
          transform: translateY(-10px) scale(0.9);
          transition: opacity 0.22s ease, transform 0.22s cubic-bezier(0.22, 1, 0.36, 1);
          overflow: hidden;
        }
        .huss-card.visible {
          opacity: 1;
          transform: translateY(0) scale(1);
        }
        .huss-card.pop {
          animation: hussPop 0.28s cubic-bezier(0.34, 1.56, 0.64, 1);
        }
        @keyframes hussPop {
          0% { transform: scale(0.88); }
          50% { transform: scale(1.1); }
          100% { transform: scale(1); }
        }
        .huss-tier {
          font-size: 11px;
          font-weight: 800;
          letter-spacing: 0.8px;
          text-transform: uppercase;
          color: #ffcf4d;
          margin-bottom: 2px;
        }
        .huss-main {
          display: flex;
          align-items: baseline;
          gap: 6px;
        }
        .huss-label {
          font-size: 18px;
          font-weight: 900;
          background: linear-gradient(90deg, #ff7e5f, #feb47b);
          -webkit-background-clip: text;
          -webkit-text-fill-color: transparent;
        }
        .huss-count {
          font-size: 26px;
          font-weight: 900;
          color: #ffffff;
          text-shadow: 0 2px 10px rgba(255, 81, 47, 0.65);
          line-height: 1;
        }
        .huss-meta {
          margin-top: 4px;
          font-size: 11px;
          color: rgba(255, 255, 255, 0.72);
          display: flex;
          justify-content: space-between;
          gap: 10px;
        }
        .huss-bar {
          position: absolute;
          left: 0;
          bottom: 0;
          width: 100%;
          height: 3px;
          background: rgba(255, 255, 255, 0.12);
        }
        .huss-bar-fill {
          height: 100%;
          width: 100%;
          background: linear-gradient(90deg, #ff512f, #ffcf4d);
          transform-origin: left center;
        }
      `;

      const centerPopEl = document.createElement("div");
      centerPopEl.className = "huss-center-pop";
      const centerTextEl = document.createElement("div");
      centerTextEl.className = "huss-center-text";
      centerTextEl.textContent = "HUSS!";
      centerPopEl.appendChild(centerTextEl);

      const card = document.createElement("div");
      card.className = "huss-card";

      const tierEl = document.createElement("div");
      tierEl.className = "huss-tier";

      const mainEl = document.createElement("div");
      mainEl.className = "huss-main";

      const labelEl = document.createElement("span");
      labelEl.className = "huss-label";
      labelEl.textContent = "HUSS";

      const countEl = document.createElement("span");
      countEl.className = "huss-count";

      mainEl.appendChild(labelEl);
      mainEl.appendChild(countEl);

      const metaEl = document.createElement("div");
      metaEl.className = "huss-meta";

      const barEl = document.createElement("div");
      barEl.className = "huss-bar";
      const barFillEl = document.createElement("div");
      barFillEl.className = "huss-bar-fill";
      barEl.appendChild(barFillEl);

      card.appendChild(tierEl);
      card.appendChild(mainEl);
      card.appendChild(metaEl);
      card.appendChild(barEl);

      shadow.appendChild(style);
      shadow.appendChild(centerPopEl);
      shadow.appendChild(card);
      document.body.appendChild(host);

      this.host = host;
      this.shadow = shadow;
      this.centerPopEl = centerPopEl;
      this.card = card;
      this.badgeEl = tierEl;
      this.countEl = countEl;
      this.metaEl = metaEl;
      this.barFillEl = barFillEl;
      return true;
    }

    _getTierLabel(streak, language) {
      const th = language === "th";
      const both = language === "both";
      if (streak >= 20) {
        return th ? "👑 เทพเจ้า HUSS!" : both ? "👑 GODLIKE / เทพเจ้า!" : "👑 GODLIKE STREAK!";
      }
      if (streak >= 10) {
        return th ? "🚀 อัลตร้าคอมโบ!" : both ? "🚀 ULTRA / รัวจัด!" : "🚀 ULTRA COMBO!";
      }
      if (streak >= 5) {
        return th ? "💥 เมก้าคอมโบ!" : both ? "💥 MEGA / คอมโบ!" : "💥 MEGA COMBO!";
      }
      if (streak >= 3) {
        return th ? "⚡ ต่อเนื่อง!" : both ? "⚡ STREAK / ต่อเนื่อง!" : "⚡ ON FIRE!";
      }
      return th ? "🔥 สะสมคอมโบ" : both ? "🔥 COMBO / คอมโบ" : "🔥 HUSS COMBO";
    }

    _triggerCenterPop() {
      if (!this.centerPopEl) return;
      this.centerPopEl.classList.remove("active");
      void this.centerPopEl.offsetWidth;
      this.centerPopEl.classList.add("active");

      clearTimeout(this.centerHideTimer);
      this.centerHideTimer = setTimeout(() => {
        if (this.centerPopEl) {
          this.centerPopEl.classList.remove("active");
        }
      }, 500);
    }

    show(stats, streakTimeoutSec = 12, language = "both") {
      if (!this._ensureMounted()) return;

      this._triggerCenterPop();

      const { currentStreak, bestStreak, totalCount } = stats;
      this.badgeEl.textContent = this._getTierLabel(currentStreak, language);
      this.countEl.textContent = `x${currentStreak}`;

      if (language === "th") {
        this.metaEl.textContent = `สูงสุด: x${bestStreak} • รวม: ${totalCount}`;
      } else if (language === "en") {
        this.metaEl.textContent = `Best: x${bestStreak} • Total: ${totalCount}`;
      } else {
        this.metaEl.textContent = `Best: x${bestStreak} • รวม: ${totalCount}`;
      }

      // Trigger pop animation on combo card
      this.card.classList.remove("pop");
      void this.card.offsetWidth;
      this.card.classList.add("visible", "pop");

      // Animate countdown bar
      if (this.barAnim) {
        this.barAnim.cancel();
      }
      const timeoutMs = Math.max(2, Number(streakTimeoutSec) || 12) * 1000;
      if (typeof this.barFillEl.animate === "function") {
        this.barAnim = this.barFillEl.animate(
          [{ transform: "scaleX(1)" }, { transform: "scaleX(0)" }],
          { duration: timeoutMs, easing: "linear", fill: "forwards" }
        );
      }

      clearTimeout(this.hideTimer);
      this.hideTimer = setTimeout(() => {
        if (this.card) {
          this.card.classList.remove("visible");
        }
      }, 2600);
    }

    hide() {
      clearTimeout(this.hideTimer);
      clearTimeout(this.centerHideTimer);
      if (this.card) {
        this.card.classList.remove("visible");
      }
      if (this.centerPopEl) {
        this.centerPopEl.classList.remove("active");
      }
    }
  }

  root.HussComboHud = HussComboHud;
})(window);
