/*
    Liquify Minimize: a minimized window pours into its task manager icon,
    stretching toward it as it goes; restoring springs it back out and lets
    it wobble to rest.

    SPDX-FileCopyrightText: 2026 Abbas-AG
    SPDX-License-Identifier: GPL-3.0-or-later

    A minimize interrupted by a restore (or the other way round) turns the
    running flight round from where it is, so fast clicks on a task never
    jump. KWin reports `animationEnded` once per finished animation (not on
    cancel), so each window keeps a count of what is still running.
*/
"use strict";

class LiquifyMinimize {
    constructor() {
        effect.configChanged.connect(this.loadConfig.bind(this));
        effect.animationEnded.connect(this.onAnimationEnded.bind(this));
        effects.windowAdded.connect(this.watch.bind(this));
        for (const w of effects.stackingOrder) {
            this.watch(w);
        }
        this.loadConfig();
    }

    loadConfig() {
        const speed = Math.max(0.25, Math.min(3, effect.readConfig("Speed", 1.0)));
        this.jelly = Math.max(0, Math.min(2, effect.readConfig("Jelly", 1.0)));
        this.enabled = animationTime(100) > 0;
        this.minTime = Math.round(330 * speed);
        this.restoreTime = Math.round(400 * speed);
        this.settleTime = Math.round(560 * speed);
    }

    watch(w) {
        if (w.liquifyMinWatched) {
            return;
        }
        w.liquifyMinWatched = true;
        w.minimizedChanged.connect(() => {
            if (w.minimized) {
                this.minimize(w);
            } else {
                this.restore(w);
            }
        });
    }

    // where the window goes: its task icon, or (no task manager) just below
    // the middle of the window
    target(w) {
        const g = w.geometry;
        const icon = w.iconGeometry;
        if (icon.width > 0 && icon.height > 0) {
            return { x: icon.x, y: icon.y, width: icon.width, height: icon.height };
        }
        return { x: g.x + g.width / 2 - 24, y: g.y + g.height + 40, width: 48, height: 48 };
    }

    flight(w) {
        const g = w.geometry;
        const t = this.target(w);
        return {
            icon: { size: { value1: t.width, value2: t.height },
                    move: { value1: t.x - g.x - (g.width - t.width) / 2, value2: t.y - g.y - (g.height - t.height) / 2 } },
            window: { size: { value1: g.width, value2: g.height }, move: { value1: 0, value2: 0 } },
        };
    }

    // ------------------------------------------------------------ bookkeeping
    started(w, ids) {
        const list = [].concat(ids);
        w.liquifyMinCount = (w.liquifyMinCount || 0) + list.length;
        return list;
    }

    stop(w) {
        for (const key of ["liquifyFlight", "liquifySettle"]) {
            if (w[key]) {
                cancel(w[key].ids);
                w[key] = null;
            }
        }
        w.liquifyMinCount = 0;
    }

    dropSettle(w) {
        if (w.liquifySettle) {
            cancel(w.liquifySettle.ids);
            w.liquifyMinCount = Math.max(0, (w.liquifyMinCount || 0) - w.liquifySettle.ids.length);
            w.liquifySettle = null;
        }
    }

    // A flight is still running: send it toward `toIcon`. Returns false if
    // there is nothing left to turn round.
    turn(w, toIcon) {
        const f = w.liquifyFlight;
        if (!f || !(w.liquifyMinCount > 0)) {
            return false;
        }
        // a "minimize" flight's forward is toward the icon, a "restore" one's away
        const dir = (f.kind === "minimize") === toIcon ? Effect.Forward : Effect.Backward;
        return redirect(f.ids, dir, Effect.TerminateAtSource);
    }

    // ------------------------------------------------------------ motion
    minimize(w) {
        if (!this.enabled || effects.hasActiveFullScreenEffect || w.fullScreen) {
            return;
        }
        this.dropSettle(w);
        if (this.turn(w, true)) {
            return;
        }
        this.stop(w);
        w.setData(Effect.WindowForceBlurRole, true);
        const f = this.flight(w);
        w.liquifyFlight = {
            kind: "minimize",
            ids: this.started(w, animate({
                window: w,
                duration: this.minTime,
                curve: QEasingCurve.InOutCubic,
                keepAlive: false,
                animations: [
                    { type: Effect.Size, from: f.window.size, to: f.icon.size, curve: QEasingCurve.InCubic },
                    { type: Effect.Translation, from: f.window.move, to: f.icon.move, curve: QEasingCurve.InOutQuad },
                    // stretched along the way down, like something being poured
                    { type: Effect.Scale, from: { value1: 1, value2: 1 }, to: { value1: 0.86, value2: 1.10 }, curve: QEasingCurve.InQuad },
                    { type: Effect.Opacity, from: 1, to: 0, curve: QEasingCurve.InQuart },
                ],
            })),
        };
    }

    restore(w) {
        if (!this.enabled || effects.hasActiveFullScreenEffect || w.fullScreen) {
            return;
        }
        if (this.turn(w, false)) {
            return;
        }
        this.stop(w);
        w.setData(Effect.WindowForceBlurRole, true);
        const f = this.flight(w);
        w.liquifyFlight = {
            kind: "restore",
            ids: this.started(w, animate({
                window: w,
                duration: this.restoreTime,
                curve: QEasingCurve.OutQuint,
                keepAlive: false,
                animations: [
                    { type: Effect.Size, from: f.icon.size, to: f.window.size, curve: QEasingCurve.OutQuart },
                    { type: Effect.Translation, from: f.icon.move, to: f.window.move, curve: QEasingCurve.OutQuint },
                    { type: Effect.Scale, from: { value1: 0.88, value2: 1.08 }, to: { value1: 1, value2: 1 }, curve: QEasingCurve.OutCubic },
                    { type: Effect.Opacity, from: 0, to: 1, curve: QEasingCurve.OutCubic, duration: Math.round(this.restoreTime * 0.45) },
                ],
            })),
        };
        if (this.jelly > 0) {
            // the landing: a short squash that rings out
            w.liquifySettle = {
                ids: this.started(w, animate({
                    window: w,
                    duration: this.settleTime,
                    delay: Math.round(this.restoreTime * 0.55),
                    curve: QEasingCurve.OutElastic,
                    keepAlive: false,
                    animations: [
                        { type: Effect.Scale, from: { value1: 1 + 0.012 * this.jelly, value2: 1 - 0.014 * this.jelly }, to: { value1: 1, value2: 1 } },
                    ],
                })),
            };
        }
    }

    onAnimationEnded(w) {
        if (!(w.liquifyMinCount > 0)) {
            return;
        }
        w.liquifyMinCount -= 1;
        if (w.liquifyMinCount === 0) {
            w.liquifyFlight = null;
            w.liquifySettle = null;
            w.setData(Effect.WindowForceBlurRole, null);
        }
    }
}

new LiquifyMinimize();
