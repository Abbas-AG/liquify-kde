/*
    Liquify Lift: grab a window by its titlebar and it lifts off the desktop
    (a touch smaller and lighter, as if picked up); let go and it drops back
    and rings like jelly. Works alongside Wobbly Windows.

    SPDX-FileCopyrightText: 2026 Abbas-AG
    SPDX-License-Identifier: GPL-3.0-or-later

    The lift is a held animation (`set`). Letting go turns it round from
    wherever it got to, so a quick tap never snaps, and the drop wobble is a
    separate animation that starts and ends at rest.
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
        w.liquifyLift = this.started(w, set({
            window: w,
            duration: this.liftTime,
            curve: QEasingCurve.OutCubic,
            animations: [
                { type: Effect.Scale, to: 1 - 0.018 * k },
                { type: Effect.Opacity, to: 1 - 0.06 * k },
            ],
        }));
    }

    onFinish(w) {
        if (!w.liquifyLift) {
            return;
        }
        // back down from wherever the lift got to, then terminate at rest
        // (that ends it, which KWin reports like any finished animation)
        if (!redirect(w.liquifyLift, Effect.Backward, Effect.TerminateAtSource)) {
            cancel(w.liquifyLift);
            w.liquifyLiftCount = Math.max(0, (w.liquifyLiftCount || 0) - w.liquifyLift.length);
        }
        w.liquifyLift = null;
        const k = this.lift;
        w.liquifyRing = this.started(w, animate({
            window: w,
            duration: this.ringTime,
            delay: Math.round(this.dropTime * 0.5),
            curve: QEasingCurve.OutElastic,
            animations: [
                { type: Effect.Scale, from: { value1: 1 + 0.010 * k, value2: 1 - 0.012 * k }, to: { value1: 1, value2: 1 } },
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
