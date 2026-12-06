/*
    Liquify Focus: the window you switch to catches the light, a soft
    brightening that fades as it gives under your touch and springs back,
    like tapping liquid glass.

    SPDX-FileCopyrightText: 2026 Abbas-AG
    SPDX-License-Identifier: GPL-3.0-or-later

    It stays out of the way: not for windows that are just opening or coming
    back from minimized (their own animations play then), not while a window
    is dragged, not for maximized (or nearly) windows, never for fullscreen.
*/
"use strict";

class LiquifyFocus {
    constructor() {
        effect.configChanged.connect(this.loadConfig.bind(this));
        effects.windowAdded.connect(this.watch.bind(this));
        effects.windowActivated.connect(this.onActivated.bind(this));
        for (const w of effects.stackingOrder) {
            this.watch(w, true);
        }
        this.loadConfig();
    }

    loadConfig() {
        const speed = Math.max(0.25, Math.min(3, effect.readConfig("Speed", 1.0)));
        this.amount = Math.max(0, Math.min(2, effect.readConfig("Amount", 1.0)));
        this.enabled = animationTime(100) > 0 && this.amount > 0;
        this.time = Math.round(320 * speed);
        this.lightTime = Math.round(420 * speed);
    }

    watch(w, existing) {
        if (w.liquifyFocusWatched) {
            return;
        }
        w.liquifyFocusWatched = true;
        w.liquifyQuietUntil = existing ? 0 : Date.now() + 800;
        w.minimizedChanged.connect(() => {
            w.liquifyQuietUntil = Date.now() + 800;
        });
    }

    static wanted(w) {
        if (!w || w.deleted || !w.visible || w.minimized || w.fullScreen || w.move || w.resize) {
            return false;
        }
        if (w.desktopWindow || w.dock || w.popupWindow || w.lockScreen || w.outline || w.onScreenDisplay) {
            return false;
        }
        if (w.windowClass == "plasmashell plasmashell" || w.windowClass == "plasmashell org.kde.plasmashell") {
            return false;
        }
        if (!(w.hasDecoration && (w.normalWindow || w.dialog))) {
            return false;
        }
        // a maximized window would flash the whole screen and pull its
        // edges in: switching to one stays still
        const g = w.geometry;
        const s = w.screen ? w.screen.geometry : null;
        return !!s && g.width < s.width * 0.8 && g.height < s.height * 0.85;
    }

    onActivated(w) {
        if (w && !w.liquifyFocusWatched) {
            // KWin activates a new window before announcing it: this is a
            // window opening, which has its own animation
            this.watch(w, false);
            return;
        }
        if (!this.enabled || effects.hasActiveFullScreenEffect || !LiquifyFocus.wanted(w)) {
            return;
        }
        if (Date.now() < (w.liquifyQuietUntil || 0)) {
            return;
        }
        if (w.liquifyPulse) {
            cancel(w.liquifyPulse);
        }
        const k = this.amount;
        w.liquifyPulse = [].concat(animate({
            window: w,
            duration: this.time,
            curve: QEasingCurve.OutBack,
            animations: [
                // gives a little under the touch, springs back
                { type: Effect.Scale, from: { value1: 1 - 0.006 * k, value2: 1 - 0.009 * k }, to: { value1: 1, value2: 1 } },
                // and catches the light
                { type: Effect.Brightness, from: 1 + 0.07 * k, to: 1, curve: QEasingCurve.OutCubic, duration: this.lightTime },
            ],
        }));
    }
}

new LiquifyFocus();
