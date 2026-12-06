/*
    Liquify Minimize: a minimized window pours into its task manager icon,
    stretching toward it as it goes; restoring springs it back out and it
    lands with a little give.

    SPDX-FileCopyrightText: 2026 Abbas-AG
    SPDX-License-Identifier: GPL-3.0-or-later

    A minimize interrupted by a restore (or the other way round) turns the
    running flight round from where it is, so fast clicks on a task never
    jump. KWin reports `animationEnded` once per finished animation (not on
    cancel), so each window keeps a count of what is still running.

    Kept light on purpose: transforms and opacity only (no forced blur, which
    would re-blur a large moving window every frame), and short flights.

    No delayed animations: in KWin 6.8 a delayed animation queued on a window
    distorts the timing of everything else running on it (the restore used to
    crawl out of the icon, then lurch to full size). The landing spring is the
    flight's own OutBack curve instead. Windows that fill most of their
    screen land without overshoot: they would spill onto the next monitor.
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
        this.minTime = Math.round(260 * speed);
        this.restoreTime = Math.round(340 * speed);
    }

    // covers most of its screen (maximized or close): no overshoot
    static large(w) {
        const g = w.geometry;
        const s = w.screen ? w.screen.geometry : null;
        if (!s || !(s.width > 0)) {
            return true;
        }
        return g.width >= s.width * 0.8 || g.height >= s.height * 0.85;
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
        if (w.liquifyFlight) {
            cancel(w.liquifyFlight.ids);
            w.liquifyFlight = null;
        }
        w.liquifyMinCount = 0;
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
        if (this.turn(w, true)) {
            return;
        }
        this.stop(w);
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
        const f = this.flight(w);
        // the landing: squeezed narrow and tall on the way out, it springs
        // through rest and settles (OutBack); big windows just glide in
        const spring = this.jelly > 0 && !LiquifyMinimize.large(w);
        const k = spring ? this.jelly : 0.5;
        w.liquifyFlight = {
            kind: "restore",
            ids: this.started(w, animate({
                window: w,
                duration: this.restoreTime,
                curve: QEasingCurve.OutQuart,
                keepAlive: false,
                animations: [
                    { type: Effect.Size, from: f.icon.size, to: f.window.size, curve: QEasingCurve.OutQuart },
                    { type: Effect.Translation, from: f.icon.move, to: f.window.move, curve: QEasingCurve.OutQuart },
                    { type: Effect.Scale, from: { value1: 1 - 0.10 * k, value2: 1 + 0.06 * k }, to: { value1: 1, value2: 1 },
                      curve: spring ? QEasingCurve.OutBack : QEasingCurve.OutQuart },
                    { type: Effect.Opacity, from: 0, to: 1, curve: QEasingCurve.OutCubic, duration: Math.round(this.restoreTime * 0.4) },
                ],
            })),
        };
    }

    onAnimationEnded(w) {
        if (!(w.liquifyMinCount > 0)) {
            return;
        }
        w.liquifyMinCount -= 1;
        if (w.liquifyMinCount === 0) {
            w.liquifyFlight = null;
        }
    }
}

new LiquifyMinimize();
