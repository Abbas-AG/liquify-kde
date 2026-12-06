/*
    Liquify Windows: windows open like a drop of glass settling (a quick
    rise with a soft overshoot, then a fading jelly wobble) and close by
    drawing in a breath before they shrink away.

    SPDX-FileCopyrightText: 2026 Abbas-AG
    SPDX-License-Identifier: GPL-3.0-or-later

    Everything is a layered KWin animation that ends exactly at rest, so a
    window is never left scaled or faded, and every running animation of a
    window is cancelled before a new one starts.
*/
"use strict";

const blacklist = {
    // these windows have their own animations or must never move
    "ksmserver ksmserver": [],
    "ksmserver-logout-greeter ksmserver-logout-greeter": [],
    "ksplashqml ksplashqml": [],
    "spectacle org.kde.spectacle": ["region-editor"],
};

class LiquifyWindows {
    constructor() {
        effect.configChanged.connect(this.loadConfig.bind(this));
        effect.animationEnded.connect(this.onAnimationEnded.bind(this));
        effects.windowAdded.connect(this.onWindowAdded.bind(this));
        effects.windowClosed.connect(this.onWindowClosed.bind(this));
        effects.windowDataChanged.connect(this.onWindowDataChanged.bind(this));
        for (const w of effects.stackingOrder) {
            this.watch(w);
        }
        this.loadConfig();
    }

    // A window that is being dragged as it appears is a browser tab torn
    // off into its own window (or a dock being undocked): it must stay solid
    // and glued to the pointer, so any opening animation on it stops at once.
    watch(w) {
        if (w.liquifyWinWatched) {
            return;
        }
        w.liquifyWinWatched = true;
        w.windowStartUserMovedResized.connect(() => {
            if (w.liquifyCount > 0 && !w.deleted) {
                this.stop(w);
                this.forceBlur(w, false);
            }
        });
    }

    loadConfig() {
        // Durations are the effect's own (Speed in its settings), not the
        // global animation speed, so the motion keeps its shape; the global
        // "instant" setting still turns it off.
        const speed = Math.max(0.25, Math.min(3, effect.readConfig("Speed", 1.0)));
        this.jelly = Math.max(0, Math.min(2, effect.readConfig("Jelly", 1.0)));
        this.enabled = animationTime(100) > 0;
        this.openTime = Math.round(380 * speed);
        this.settleTime = Math.round(620 * speed);
        this.closeTime = Math.round(230 * speed);
    }

    static wanted(w) {
        if (w.windowClass == "plasmashell plasmashell" || w.windowClass == "plasmashell org.kde.plasmashell") {
            return w.hasDecoration;   // settings dialogs, not panels or popups
        }
        const tags = blacklist[w.windowClass];
        if (tags && (tags.length === 0 || tags.includes(w.tag))) {
            return false;
        }
        if (w.fullScreen || w.desktopWindow || w.dock || w.lockScreen || w.outline) {
            return false;   // games and the like go straight to the screen
        }
        if (w.hasDecoration) {
            return true;
        }
        if (w.popupWindow || !w.managed) {
            return false;
        }
        return w.normalWindow || w.dialog;
    }

    // KWin reports animationEnded once per finished animation (never for a
    // cancelled one, and without telling which), so each window keeps the
    // ids it may still cancel and a count of what is still running
    track(w, ids) {
        const list = [].concat(ids);
        w.liquifyIds = (w.liquifyIds || []).concat(list);
        w.liquifyCount = (w.liquifyCount || 0) + list.length;
    }

    stop(w) {
        if (w.liquifyIds && w.liquifyIds.length) {
            cancel(w.liquifyIds);
        }
        w.liquifyIds = [];
        w.liquifyCount = 0;
    }

    forceBlur(w, on) {
        // keep translucent windows blurred while they're being transformed
        w.setData(Effect.WindowForceBackgroundContrastRole, on ? true : null);
        w.setData(Effect.WindowForceBlurRole, on ? true : null);
    }

    onWindowAdded(w) {
        this.watch(w);
        if (!this.enabled || effects.hasActiveFullScreenEffect || !LiquifyWindows.wanted(w) || !w.visible) {
            return;
        }
        if (w.move || w.resize) {
            return;   // born mid-drag (a torn-off tab): no fade, no offset
        }
        if (effect.isGrabbed(w, Effect.WindowAddedGrabRole)) {
            return;
        }
        this.stop(w);
        this.forceBlur(w, true);
        const j = this.jelly;
        const g = w.geometry;
        const scr = w.screen ? w.screen.geometry : null;
        const large = !scr || g.width >= scr.width * 0.8 || g.height >= scr.height * 0.85;
        if (large) {
            // a window filling its screen (a browser opening maximized) grows
            // in without overshoot: springing past its size would spill it
            // onto the next monitor
            this.track(w, animate({
                window: w,
                duration: this.openTime,
                curve: QEasingCurve.OutQuart,
                animations: [
                    { type: Effect.Scale, from: { value1: 0.96, value2: 0.95 } },
                    { type: Effect.Opacity, from: 0, curve: QEasingCurve.OutCubic, duration: Math.round(this.openTime * 0.6) },
                ],
            }));
            return;
        }
        // rise into place with a soft overshoot (taller than wide: a little stretch)
        this.track(w, animate({
            window: w,
            duration: this.openTime,
            curve: QEasingCurve.OutBack,
            animations: [
                { type: Effect.Scale, from: { value1: 1 - 0.09 * Math.max(0.5, j), value2: 1 - 0.13 * Math.max(0.5, j) } },
                { type: Effect.Translation, from: { value1: 0, value2: 16 } },
                { type: Effect.Opacity, from: 0, curve: QEasingCurve.OutCubic, duration: Math.round(this.openTime * 0.6) },
            ],
        }));
        // then the jelly: a decaying squash-and-stretch around rest (runs
        // alongside the rise, never delayed)
        if (j > 0) {
            this.track(w, animate({
                window: w,
                duration: this.settleTime,
                curve: QEasingCurve.OutElastic,
                animations: [
                    { type: Effect.Scale, from: { value1: 1 - 0.008 * j, value2: 1 + 0.010 * j } },
                ],
            }));
        }
    }

    onWindowClosed(w) {
        if (!this.enabled || effects.hasActiveFullScreenEffect || !LiquifyWindows.wanted(w)) {
            return;
        }
        if (!w.visible || w.skipsCloseAnimation || effect.isGrabbed(w, Effect.WindowClosedGrabRole)) {
            return;
        }
        if (w.move || w.resize) {
            return;   // a dragged tab dropped back into its window: just go
        }
        this.stop(w);
        this.forceBlur(w, true);
        // a breath in (InBack swells first), then away, sinking a touch
        this.track(w, animate({
            window: w,
            duration: this.closeTime,
            curve: QEasingCurve.InBack,
            animations: [
                { type: Effect.Scale, to: { value1: 0.90, value2: 0.88 } },
                { type: Effect.Translation, to: { value1: 0, value2: 10 }, curve: QEasingCurve.InCubic },
                { type: Effect.Opacity, to: 0, curve: QEasingCurve.InQuad },
            ],
        }));
    }

    onWindowDataChanged(w, role) {
        // another effect (e.g. Overview) took the window: hand it over clean
        if ((role == Effect.WindowAddedGrabRole || role == Effect.WindowClosedGrabRole)
                && effect.isGrabbed(w, role) && w.liquifyCount > 0) {
            this.stop(w);
            this.forceBlur(w, false);
        }
    }

    onAnimationEnded(w) {
        if (!(w.liquifyCount > 0)) {
            return;
        }
        w.liquifyCount -= 1;
        if (w.liquifyCount === 0) {
            w.liquifyIds = [];
            this.forceBlur(w, false);
        }
    }
}

new LiquifyWindows();
