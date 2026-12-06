/*
    Liquify Lift: grab a window by its titlebar and it lifts off the desktop
    (a touch smaller, as if picked up; it stays fully opaque); let go and it
    drops back and rings like jelly. Works alongside Wobbly Windows.

    SPDX-FileCopyrightText: 2026 Abbas-AG
    SPDX-License-Identifier: GPL-3.0-or-later

    The lift is a held animation (`set`). Letting go replaces it with one
    elastic drop that starts from wherever the lift had got to (so a quick
    tap never snaps) and rings out at rest. No delayed animations: in KWin
    6.8 those distort the timing of whatever else runs on the window.
*/
"use strict";

class LiquifyLift {
    constructor() {
        effect.configChanged.connect(this.loadConfig.bind(this));
        effect.animationEnded.connect(this.onAnimationEnded.bind(this));
        effects.windowAdded.connect(this.watch.bind(this));
        effects.windowClosed.connect(this.drop.bind(this));
        for (const w of effects.stackingOrder) {
            this.watch(w);
        }
        this.loadConfig();
    }

    // move/resize signals belong to each window
    watch(w) {
        if (w.liquifyLiftWatched) {
            return;
        }
        w.liquifyLiftWatched = true;
        w.windowStartUserMovedResized.connect(this.onStart.bind(this));
        w.windowFinishUserMovedResized.connect(this.onFinish.bind(this));
    }

    loadConfig() {
        const speed = Math.max(0.25, Math.min(3, effect.readConfig("Speed", 1.0)));
        this.lift = Math.max(0, Math.min(2, effect.readConfig("Lift", 1.0)));
        this.enabled = animationTime(100) > 0 && this.lift > 0;
        this.liftTime = Math.round(170 * speed);
        this.dropTime = Math.round(210 * speed);
        this.ringTime = Math.round(520 * speed);
    }

    onStart(w) {
        if (!this.enabled || !w.move || w.fullScreen || effects.hasActiveFullScreenEffect) {
            return;
        }
        this.drop(w);
        const k = this.lift;
        w.liquifyLiftAt = Date.now();
        w.liquifyLift = this.started(w, set({
            window: w,
            duration: this.liftTime,
            curve: QEasingCurve.OutCubic,
            animations: [
                { type: Effect.Scale, to: 1 - 0.018 * k },
            ],
        }));
    }

    onFinish(w) {
        if (!w.liquifyLift) {
            return;
        }
        // where the lift had got to (OutCubic over liftTime)
        const k = this.lift;
        const p = Math.max(0, Math.min(1, (Date.now() - (w.liquifyLiftAt || 0)) / this.liftTime));
        const at = 1 - 0.018 * k * (1 - Math.pow(1 - p, 3));
        cancel(w.liquifyLift);
        w.liquifyLiftCount = Math.max(0, (w.liquifyLiftCount || 0) - w.liquifyLift.length);
        w.liquifyLift = null;
        // big windows settle without ringing past their size
        const g = w.geometry;
        const scr = w.screen ? w.screen.geometry : null;
        const large = !scr || g.width >= scr.width * 0.8 || g.height >= scr.height * 0.85;
        w.liquifyRing = this.started(w, animate({
            window: w,
            duration: large ? this.dropTime : this.ringTime,
            curve: large ? QEasingCurve.OutCubic : QEasingCurve.OutElastic,
            animations: [
                { type: Effect.Scale, from: { value1: at, value2: at }, to: { value1: 1, value2: 1 } },
            ],
        }));
    }

    started(w, ids) {
        const list = [].concat(ids);
        w.liquifyLiftCount = (w.liquifyLiftCount || 0) + list.length;
        return list;
    }

    // a window closing mid-drag must not keep a held animation
    drop(w) {
        if (w.liquifyLift) {
            cancel(w.liquifyLift);
            w.liquifyLift = null;
        }
        if (w.liquifyRing) {
            cancel(w.liquifyRing);
            w.liquifyRing = null;
        }
        w.liquifyLiftCount = 0;
    }

    onAnimationEnded(w) {
        if (!(w.liquifyLiftCount > 0)) {
            return;
        }
        w.liquifyLiftCount -= 1;
        if (w.liquifyLiftCount === 0) {
            w.liquifyRing = null;
        }
    }
}

new LiquifyLift();
