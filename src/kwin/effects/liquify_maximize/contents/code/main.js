/*
    Liquify Maximize: maximizing or restoring a window morphs it to its new
    size (cross-fading the old contents into the new), then it settles like
    a liquid finding its level.

    SPDX-FileCopyrightText: 2012 Martin Gräßlin <mgraesslin@kde.org> (KWin's Maximize effect, which this builds on)
    SPDX-FileCopyrightText: 2026 Abbas-AG
    SPDX-License-Identifier: GPL-3.0-or-later

    Transforms only: no forced blur, so a full-screen-sized morph stays cheap.
    KWin reports `animationEnded` once per finished animation and never for a
    cancelled one, so each window counts what is still running.
*/
"use strict";

class LiquifyMaximize {
    constructor() {
        effect.configChanged.connect(this.loadConfig.bind(this));
        effect.animationEnded.connect(this.onAnimationEnded.bind(this));
        effects.windowAdded.connect(this.manage.bind(this));
        for (const w of effects.stackingOrder) {
            this.manage(w);
        }
        this.loadConfig();
    }

    loadConfig() {
        const speed = Math.max(0.25, Math.min(3, effect.readConfig("Speed", 1.0)));
        this.jelly = Math.max(0, Math.min(2, effect.readConfig("Jelly", 1.0)));
        this.enabled = animationTime(100) > 0;
        this.morphTime = Math.round(280 * speed);
        this.settleTime = Math.round(440 * speed);
    }

    manage(w) {
        if (w.liquifyMaxWatched) {
            return;
        }
        w.liquifyMaxWatched = true;
        w.windowFrameGeometryChanged.connect(this.onGeometryChanged.bind(this));
        w.windowMaximizedStateChanged.connect(this.onMaximized.bind(this));
        w.windowMaximizedStateAboutToChange.connect(this.onAboutToMaximize.bind(this));
    }

    started(w, ids) {
        const list = [].concat(ids);
        w.liquifyMaxIds = (w.liquifyMaxIds || []).concat(list);
        w.liquifyMaxCount = (w.liquifyMaxCount || 0) + list.length;
        return list;
    }

    stop(w) {
        if (w.liquifyMaxIds && w.liquifyMaxIds.length) {
            cancel(w.liquifyMaxIds);
        }
        w.liquifyMaxIds = [];
        w.liquifyMaxCount = 0;
        w.liquifyMorph = null;
        w.liquifyFade = null;
    }

    onAboutToMaximize(w) {
        if (!this.enabled || !w.visible || w.fullScreen) {
            return;
        }
        this.stop(w);
        w.liquifyOldGeometry = Object.assign({}, w.geometry);
        // the old contents fade into the new while the window morphs
        w.liquifyFade = this.started(w, animate({
            window: w,
            duration: this.morphTime,
            animations: [{ type: Effect.CrossFadePrevious, from: 0.0, to: 1.0, curve: QEasingCurve.OutCubic }],
        }));
    }

    onMaximized(w) {
        if (!this.enabled || !w.visible || !w.liquifyOldGeometry || w.fullScreen) {
            return;
        }
        const from = w.liquifyOldGeometry;
        const to = w.geometry;
        w.liquifyMorph = this.started(w, animate({
            window: w,
            duration: this.morphTime,
            curve: QEasingCurve.OutQuart,
            animations: [
                { type: Effect.Size, from: { value1: from.width, value2: from.height }, to: { value1: to.width, value2: to.height } },
                { type: Effect.Translation,
                  from: { value1: from.x - to.x - (to.width / 2 - from.width / 2), value2: from.y - to.y - (to.height / 2 - from.height / 2) },
                  to: { value1: 0, value2: 0 } },
            ],
        }));
        if (w.liquifyFade) {
            // finish the cross-fade on the same frame as the morph
            retarget(w.liquifyFade, 1.0, this.morphTime);
        }
        if (this.jelly > 0) {
            // settling: a gentle squash that rings out as the morph lands
            const k = this.jelly;
            this.started(w, animate({
                window: w,
                duration: this.settleTime,
                delay: Math.round(this.morphTime * 0.75),
                curve: QEasingCurve.OutElastic,
                animations: [
                    { type: Effect.Scale, from: { value1: 1 + 0.005 * k, value2: 1 - 0.006 * k }, to: { value1: 1, value2: 1 } },
                ],
            }));
        }
    }

    // resized again mid-animation (another snap, a client resize): let go
    onGeometryChanged(w, old) {
        if (!(w.liquifyMaxCount > 0) || !w.liquifyMorph || !w.liquifyOldGeometry) {
            return;
        }
        if (w.geometry.width == old.width && w.geometry.height == old.height) {
            return;
        }
        if (w.liquifyOldGeometry.width == old.width && w.liquifyOldGeometry.height == old.height) {
            return;
        }
        this.stop(w);
    }

    onAnimationEnded(w) {
        if (!(w.liquifyMaxCount > 0)) {
            return;
        }
        w.liquifyMaxCount -= 1;
        if (w.liquifyMaxCount === 0) {
            w.liquifyMaxIds = [];
            w.liquifyMorph = null;
            w.liquifyFade = null;
            w.liquifyOldGeometry = null;
        }
    }
}

new LiquifyMaximize();
