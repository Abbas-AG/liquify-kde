/*
    Liquify Popups: menus unfold from the side they were opened from with a
    small spring; tooltips and other small popups bloom in. Closing is a
    quick fade so nothing ever lingers under the pointer.

    SPDX-FileCopyrightText: 2026 Abbas-AG
    SPDX-License-Identifier: GPL-3.0-or-later
*/
"use strict";

class LiquifyPopups {
    constructor() {
        effect.configChanged.connect(this.loadConfig.bind(this));
        effect.animationEnded.connect(this.onAnimationEnded.bind(this));
        effects.windowAdded.connect(this.onWindowAdded.bind(this));
        effects.windowClosed.connect(this.onWindowClosed.bind(this));
        effects.windowDataChanged.connect(this.onWindowDataChanged.bind(this));
        this.loadConfig();
    }

    loadConfig() {
        const speed = Math.max(0.25, Math.min(3, effect.readConfig("Speed", 1.0)));
        this.enabled = animationTime(100) > 0;
        this.menuIn = Math.round(190 * speed);
        this.tipIn = Math.round(150 * speed);
        this.out = Math.round(110 * speed);
    }

    // menus and tooltips only: Plasma's own panel popups slide (Sliding
    // Popups), notifications have theirs, and anything fullscreen is left alone
    static kind(w) {
        if (w.appletPopup || w.notification || w.criticalNotification || w.onScreenDisplay || w.fullScreen) {
            return null;
        }
        if (w.windowClass == "plasmashell plasmashell" || w.windowClass == "plasmashell org.kde.plasmashell") {
            return w.tooltip ? "tip" : null;
        }
        if (w.lockScreen || w.outline || w.dndIcon) {
            return null;
        }
        if (w.tooltip) {
            return "tip";
        }
        if (w.popupMenu || w.dropdownMenu || w.comboBox || w.menu) {
            return "menu";
        }
        if (w.popupWindow) {
            // Wayland popups carry no type: small ones read as tooltips
            return (w.height < 64 && w.width < 520) ? "tip" : "menu";
        }
        return null;
    }

    // KWin reports animationEnded once per finished animation (not for
    // cancelled ones), so count what is still running on each popup
    stop(w) {
        if (w.liquifyPopIds && w.liquifyPopIds.length) {
            cancel(w.liquifyPopIds);
        }
        w.liquifyPopIds = [];
        w.liquifyPopCount = 0;
    }

    track(w, ids) {
        const list = [].concat(ids);
        w.liquifyPopIds = (w.liquifyPopIds || []).concat(list);
        w.liquifyPopCount = (w.liquifyPopCount || 0) + list.length;
    }

    onWindowAdded(w) {
        const kind = LiquifyPopups.kind(w);
        if (!this.enabled || !kind || effects.hasActiveFullScreenEffect || !w.visible) {
            return;
        }
        if (effect.isGrabbed(w, Effect.WindowAddedGrabRole)) {
            return;
        }
        this.stop(w);
        w.setData(Effect.WindowForceBlurRole, true);
        w.setData(Effect.WindowForceBackgroundContrastRole, true);
        if (kind === "menu") {
            // unfold from the edge nearest the pointer (menus opened from a
            // bottom panel grow upwards); scale and a matching translation
            // keep that edge still for the whole animation
            const g = w.geometry;
            const fromBelow = effects.cursorPos.y > g.y + g.height / 2;
            const sy = 0.90, sx = 0.97;
            const shift = (1 - sy) * g.height / 2 * (fromBelow ? 1 : -1);
            this.track(w, animate({
                window: w,
                duration: this.menuIn,
                curve: QEasingCurve.OutBack,
                animations: [
                    { type: Effect.Scale, from: { value1: sx, value2: sy } },
                    { type: Effect.Translation, from: { value1: 0, value2: shift } },
                    { type: Effect.Opacity, from: 0, curve: QEasingCurve.OutCubic, duration: Math.round(this.menuIn * 0.7) },
                ],
            }));
        } else {
            this.track(w, animate({
                window: w,
                duration: this.tipIn,
                curve: QEasingCurve.OutCubic,
                animations: [
                    { type: Effect.Scale, from: 0.94 },
                    { type: Effect.Opacity, from: 0 },
                ],
            }));
        }
    }

    onWindowClosed(w) {
        const kind = LiquifyPopups.kind(w);
        if (!this.enabled || !kind || effects.hasActiveFullScreenEffect || !w.visible || w.skipsCloseAnimation) {
            return;
        }
        if (effect.isGrabbed(w, Effect.WindowClosedGrabRole)) {
            return;
        }
        this.stop(w);
        w.setData(Effect.WindowForceBlurRole, true);
        w.setData(Effect.WindowForceBackgroundContrastRole, true);
        this.track(w, animate({
            window: w,
            duration: this.out,
            curve: QEasingCurve.InCubic,
            animations: [
                { type: Effect.Scale, to: kind === "menu" ? 0.97 : 0.96 },
                { type: Effect.Opacity, to: 0, curve: QEasingCurve.InQuad },
            ],
        }));
    }

    onWindowDataChanged(w, role) {
        if ((role == Effect.WindowAddedGrabRole || role == Effect.WindowClosedGrabRole)
                && effect.isGrabbed(w, role) && w.liquifyPopCount > 0) {
            this.stop(w);
            w.setData(Effect.WindowForceBlurRole, null);
            w.setData(Effect.WindowForceBackgroundContrastRole, null);
        }
    }

    onAnimationEnded(w) {
        if (!(w.liquifyPopCount > 0)) {
            return;
        }
        w.liquifyPopCount -= 1;
        if (w.liquifyPopCount === 0) {
            w.liquifyPopIds = [];
            w.setData(Effect.WindowForceBlurRole, null);
            w.setData(Effect.WindowForceBackgroundContrastRole, null);
        }
    }
}

new LiquifyPopups();
