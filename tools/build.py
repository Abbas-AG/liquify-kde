#!/usr/bin/env python3
"""Builds the Liquify KDE theme's generated files into ../src from one set of tokens.

    python3 tools/build.py

Generated: the Plasma Style SVGs, its `colors`, the colour scheme and the
Aurorae window decoration. Everything else in src/ (KWin effects, global
theme, splash) is hand-written.
"""
import os, sys, json, shutil

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from svg import Svg, num, hexc, rect_path, rrect_path
from frames import frame, mask, shadow, hints, CELLS
import tokens as T
import aurorae

# the accent is painted through Plasma's colour-scheme class, so panels,
# popups and controls follow the accent colour chosen in System Settings
PLASMA_SCHEME = {tuple(T.ACCENT): "ColorScheme-Highlight"}

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "src")
PLASMA = os.path.join(SRC, "plasma", "desktoptheme", T.ID)


def out(rel, svg):
    p = os.path.join(PLASMA, rel)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    svg.save(p)


# ---------------------------------------------------------------- surfaces
def surface(fill_alpha, kind, with_shadow=True):
    """dialogs/background, widgets/panel-background, widgets/tooltip, widgets/background."""
    spec = T.SURFACES[kind]
    s = Svg()
    b, r, m = spec["border"], spec["radius"], spec["margin"]
    fill = (spec.get("tint", T.GLASS), fill_alpha)
    w, h = frame(s, "", 0, 0, b, b, C=16, r=r, fill=fill, rim=T.RIM, sheen=T.SHEEN, glow=T.GLOW, margins=(m, m, m, m))
    # (FrameSvg reads the unprefixed hint-*-margin as the content margins)
    mask(s, "mask", w + 40, 0, b, b, C=16, r=r)
    if kind == "panel":
        hints(s, "thick", w + 40 + w + 10, 0, (8, 8, 8, 8))
    if with_shadow and spec.get("shadow"):
        blur, dy, a = spec["shadow"]
        shadow(s, "shadow", 0, h + 30, r, blur, dy, a)
    return s


def plasma_surfaces():
    for kind, rel in (("dialog", "dialogs/background.svg"), ("panel", "widgets/panel-background.svg"),
                      ("tooltip", "widgets/tooltip.svg"), ("widget", "widgets/background.svg")):
        spec = T.SURFACES[kind]
        out(rel, surface(spec["alpha"], kind))
        out("translucent/" + rel, surface(spec["alpha_blur"], kind))
        if kind != "widget":
            out("opaque/" + rel, surface(1.0, kind))
            out("solid/" + rel, surface(1.0, kind))
        else:
            out("solid/" + rel, surface(1.0, kind))


# ---------------------------------------------------------------- tasks
TASK_STATES = {
    # state: (fill alpha, rim scale, indicator (color, alpha) or None, tint)
    "normal": (0.0, 0.0, (T.ACCENT, 0.55), T.WHITE),
    "normal-hover": (0.07, 0.8, (T.ACCENT, 0.75), T.WHITE),
    "launcher-hover": (0.07, 0.8, None, T.WHITE),
    "hover": (0.07, 0.8, None, T.WHITE),
    "focus": (0.11, 1.0, (T.ACCENT, 1.0), T.WHITE),
    "focus-hover": (0.15, 1.15, (T.ACCENT, 1.0), T.WHITE),
    "minimized": (0.0, 0.0, (T.WHITE, 0.32), T.WHITE),
    "minimized-hover": (0.08, 0.8, (T.WHITE, 0.5), T.WHITE),
    "attention": (0.20, 1.0, (T.AMBER, 1.0), T.AMBER),
    "attention-hover": (0.26, 1.1, (T.AMBER, 1.0), T.AMBER),
    "progress": (0.24, 0.0, None, T.ACCENT),
}


def tasks():
    s = Svg()
    b, inset, r, C = 12, 2, 10, 16
    y = 0
    for loc in ("", "north-", "west-", "east-"):   # "" = south (bottom panel), the fallback
        x = 0
        edge = {"": "bottom", "north-": "top", "west-": "left", "east-": "right"}[loc]
        for state, (fa, rim_k, ind, tint) in TASK_STATES.items():
            def indicator(svg, name, cell, ind=ind, edge=edge):
                if not ind or name != edge:
                    return ""
                x0, y0, x1, y1 = cell
                t = 3.0  # bar thickness
                if edge == "bottom":
                    d = rect_path(x0, y1 - inset - t, x1, y1 - inset)
                elif edge == "top":
                    d = rect_path(x0, y0 + inset, x1, y0 + inset + t)
                elif edge == "left":
                    d = rect_path(x0 + inset, y0, x0 + inset + t, y1)
                else:
                    d = rect_path(x1 - inset - t, y0, x1 - inset, y1)
                return f'<path d="{d}" {svg.solid(*ind)}/>'
            rim = T.rim(rim_k * 0.75) if rim_k else None
            fill = (tint, fa) if fa else None
            prefix = loc + state
            w, h = frame(s, prefix, x, y, b, b, C=C, inset=inset, r=r, fill=fill, rim=rim, extra=indicator,
                         margins=(4, 4, 4, 4))
            x += w + 16
        y += 2 * b + C + 16
    # group expander arrows (the non-icon task manager)
    gx = 0
    for name, pts in (("group-expander-top", "1,6 5,2 9,6"), ("group-expander-bottom", "1,2 5,6 9,2"),
                      ("group-expander-left", "6,1 2,5 6,9"), ("group-expander-right", "2,1 6,5 2,9")):
        s.group(name, gx, y, 10, 10, f'<polyline points="{" ".join(f"{gx + float(p.split(",")[0])},{y + float(p.split(",")[1])}" for p in pts.split())}" '
                                     f'fill="none" stroke="{hexc(T.TEXT)}" stroke-opacity="0.7" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"/>')
        gx += 14
    out("widgets/tasks.svg", s)


# ---------------------------------------------------------------- list items, buttons, fields
def viewitem():
    s = Svg()
    b, r = 8, 8
    x = 0
    for prefix, fill, rim in (("normal", None, None),
                              ("hover", (T.WHITE, 0.07), ((T.WHITE, 0.10), (T.WHITE, 0.03))),
                              ("selected", (T.ACCENT, 0.24), ((T.ACCENT, 0.55), (T.ACCENT, 0.25))),
                              ("selected+hover", (T.ACCENT, 0.32), ((T.ACCENT, 0.7), (T.ACCENT, 0.3)))):
        w, h = frame(s, prefix, x, 0, b, b, C=16, r=r, fill=fill, rim=rim, margins=(4, 4, 4, 4))
        x += w + 16
    out("widgets/viewitem.svg", s)


def button():
    s = Svg()
    b, r = 12, 10
    x = 0
    states = (
        ("normal", (T.WHITE, 0.09), T.rim(1.0), None),
        ("hover", (T.WHITE, 0.14), T.rim(1.35), None),
        ("pressed", (T.WHITE, 0.05), ((T.WHITE, 0.05), (T.WHITE, 0.12)), None),
        ("focus", (T.WHITE, 0.10), T.rim(1.0), (T.ACCENT, 0.9)),
        ("toolbutton-hover", (T.WHITE, 0.09), T.rim(0.9), None),
        ("toolbutton-pressed", (T.WHITE, 0.05), ((T.WHITE, 0.04), (T.WHITE, 0.10)), None),
        ("toolbutton-focus", None, None, (T.ACCENT, 0.9)),
    )
    for prefix, fill, rim, ring in states:
        w, h = frame(s, prefix, x, 0, b, b, C=16, r=r, fill=fill, rim=rim, ring=ring, margins=(8, 6, 8, 6))
        x += w + 16
    out("widgets/button.svg", s)


def lineedit():
    s = Svg()
    b, r = 12, 10
    x = 0
    sunk = ((T.WHITE, 0.05), (T.WHITE, 0.12))  # a field sits in the glass: lit from below
    for prefix, fill, rim, ring in (("base", (T.BLACK, 0.18), sunk, None),
                                    ("hover", None, ((T.WHITE, 0.10), (T.WHITE, 0.20)), None),
                                    ("focus", None, None, (T.ACCENT, 0.95)),
                                    ("focusframe", None, None, (T.ACCENT, 0.95))):
        w, h = frame(s, prefix, x, 0, b, b, C=16, r=r, fill=fill, rim=rim, ring=ring, margins=(8, 6, 8, 6))
        x += w + 16
    out("widgets/lineedit.svg", s)


def plasmoidheading():
    """The strip at the top (and bottom) of applet popups and notifications.
    No hard rule across the glass: a faint hairline that fades out before it
    reaches the rounded sides. Notifications draw their timeout bar right
    over the header's bottom edge, so that line stays very quiet."""
    s = Svg()
    F, b, C = 24, 8, 16     # fade length at each end, border, centre
    a = 0.07

    def line(edge):
        def f(svg, name, cell):
            x0, y0, x1, y1 = cell
            if not name.startswith(edge):
                return ""
            ys = (y1 - 1, y1) if edge == "bottom" else (y0, y0 + 1)
            d = rect_path(x0, ys[0], x1, ys[1])
            if name.endswith("left"):
                paint = svg.lin_user(x0, 0, x1, 0, [(0, T.WHITE, 0), (1, T.WHITE, a)])
            elif name.endswith("right"):
                paint = svg.lin_user(x0, 0, x1, 0, [(0, T.WHITE, a), (1, T.WHITE, 0)])
            else:
                paint = svg.solid(T.WHITE, a)
            return f'<path d="{d}" {paint}/>'
        return f
    w, h = frame(s, "header", 0, 0, F, b, F, b, C=C, r=0, extra=line("bottom"))
    frame(s, "footer", w + 16, 0, F, b, F, b, C=C, r=0, extra=line("top"))
    hints(s, "", 2 * w + 40, 0, (8, 8, 8, 8))
    s.hint("hint-stretch-borders", 2 * w + 60, 0, 2, 2)
    out("widgets/plasmoidheading.svg", s)


def tabbar():
    """Liquify's GlassTabs: the current tab sits in a lens of glass. Plasma
    also uses this for the highlight behind a panel icon whose popup is open."""
    s = Svg()
    b, r = 8, 8
    x = 0
    for loc in ("south", "north", "west", "east"):
        frame(s, f"{loc}-active-tab", x, 0, b, b, C=16, inset=1, r=r - 1, fill=(T.WHITE, 0.12), rim=T.rim(1.15),
              sheen=T.SHEEN, margins=(8, 4, 8, 4))
        x += 2 * b + 16 + 30
    out("widgets/tabbar.svg", s)


# ---------------------------------------------------------------- controls
def switch():
    """Liquify's GlassSwitch: a capsule track (accent when on) and a round
    glass knob."""
    s = Svg()
    th, tw = 20, 36          # bar size hint
    rr = th / 2
    def track(prefix, x, fill, rim):
        # 3-slice capsule: left cap, stretchable centre, right cap
        cells = (("left", x, rr), ("center", x + rr, 16), ("right", x + rr + 16, rr))
        for name, cx, w in cells:
            if name == "left":
                d = f"M{num(cx + rr)},0 A{num(rr)},{num(rr)} 0 0 0 {num(cx + rr)},{num(th)} Z"
            elif name == "right":
                d = f"M{num(cx)},0 A{num(rr)},{num(rr)} 0 0 1 {num(cx)},{num(th)} Z"
            else:
                d = rect_path(cx, 0, cx + w, th)
            body = f'<path d="{d}" {s.solid(*fill)}/>'
            if rim:
                body += f'<path d="{d}" fill="none" stroke="{hexc(rim[0])}" stroke-opacity="{num(rim[1])}" stroke-width="1"/>' if name != "center" else \
                    f'<path d="{rect_path(cx, 0, cx + w, 1)}" {s.solid(*rim)}/><path d="{rect_path(cx, th - 1, cx + w, th)}" {s.solid(rim[0], rim[1] * 0.5)}/>'
            s.group(f"{prefix}-{name}", cx, 0, w, th, body)
        return x + 2 * rr + 16
    x = track("inactive", 0, (T.WHITE, 0.16), (T.WHITE, 0.14)) + 10
    x = track("active", x, (T.ACCENT, 0.95), (T.WHITE, 0.28)) + 10
    s.hint("hint-bar-size", x, 0, tw, th)
    x += tw + 10
    # knob: white glass disc with a soft shadow; hover/pressed lift it
    k = th - 4
    for name, extra_r, a in (("handle", 0, 1.0), ("handle-hover", 0, 1.0), ("handle-pressed", 1.0, 1.0)):
        cx = x + th / 2
        body = (f'<circle cx="{num(cx)}" cy="{num(th / 2)}" r="{num(k / 2 + extra_r)}" {s.solid(T.KNOB, a)}/>'
                f'<circle cx="{num(cx)}" cy="{num(th / 2)}" r="{num(k / 2 + extra_r - 0.5)}" fill="none" stroke="#ffffff" stroke-opacity="0.9" stroke-width="1"/>')
        s.group(name, x, 0, th, th, body)
        x += th + 6
    cx = x + th / 2
    s.group("handle-shadow", x, 0, th, th,
            f'<circle cx="{num(cx)}" cy="{num(th / 2 + 1)}" r="{num(k / 2 + 1.5)}" {s.radial_user(cx, th / 2 + 1, k / 2 + 1.5, [(0, T.BLACK, 0.35), (0.75, T.BLACK, 0.25), (1, T.BLACK, 0)])}/>')
    x += th + 6
    cx = x + th / 2
    s.group("handle-focus", x, 0, th, th,
            f'<circle cx="{num(cx)}" cy="{num(th / 2)}" r="{num(th / 2 - 0.75)}" {s.stroke(T.ACCENT, 1.0, 1.5)}/>')
    s.hint("hint-stretch-borders", x + th + 10, 0, 2, 2)
    out("widgets/switch.svg", s)


def slider():
    """GlassSlider: a slim groove, accent fill, and a round glass thumb."""
    s = Svg()
    g = 4  # groove border
    w, h = frame(s, "groove", 0, 0, g, g, C=8, r=2, fill=(T.WHITE, 0.16))
    w2, _ = frame(s, "groove-highlight", w + 10, 0, g, g, C=8, r=2, fill=(T.ACCENT, 1.0))
    x = w + w2 + 30
    hs = 20
    k = 16
    for orient in ("horizontal", "vertical"):
        for name, rr, ring in (("handle", k / 2, None), ("hover", k / 2 + 0.5, None), ("focus", k / 2, T.ACCENT)):
            cx, cy = x + hs / 2, hs / 2
            body = (f'<circle cx="{num(cx)}" cy="{num(cy)}" r="{num(rr)}" {s.solid(T.KNOB)}/>'
                    f'<circle cx="{num(cx)}" cy="{num(cy)}" r="{num(rr - 0.5)}" fill="none" stroke="#ffffff" stroke-width="1"/>')
            if ring:
                body = f'<circle cx="{num(cx)}" cy="{num(cy)}" r="{num(hs / 2 - 0.75)}" {s.stroke(ring, 1.0, 1.5)}/>'
            s.group(f"{orient}-slider-{name}", x, 0, hs, hs, body)
            x += hs + 6
        cx, cy = x + hs / 2, hs / 2 + 1
        s.group(f"{orient}-slider-shadow", x, 0, hs, hs + 2,
                f'<circle cx="{num(cx)}" cy="{num(cy)}" r="{num(k / 2 + 2)}" {s.radial_user(cx, cy, k / 2 + 2, [(0, T.BLACK, 0.35), (0.7, T.BLACK, 0.22), (1, T.BLACK, 0)])}/>')
        x += hs + 10
    s.hint("hint-handle-size", x, 0, hs, hs)
    out("widgets/slider.svg", s)


def scrollbar():
    """Thin overlay scrollbars: a rounded thumb that thickens under the pointer."""
    s = Svg()
    x = 0
    for prefix, a in (("slider", 0.28), ("mouseover-slider", 0.45)):
        w, h = frame(s, prefix, x, 0, 4, 4, C=8, r=4, inset=0, fill=(T.WHITE, a))
        x += w + 10
    for prefix in ("background-vertical", "background-horizontal"):
        w, h = frame(s, prefix, x, 0, 4, 4, C=8, r=4, fill=None)
        x += w + 10
    s.hint("hint-scrollbar-size", x, 0, 10, 10)
    out("widgets/scrollbar.svg", s)


# ---------------------------------------------------------------- metadata
def plasma_meta():
    os.makedirs(PLASMA, exist_ok=True)
    meta = {
        "KPlugin": {
            "Authors": [{"Name": T.AUTHOR}],
            "Category": "",
            "Description": T.DESCRIPTION,
            "EnabledByDefault": True,
            "Id": T.ID,
            "License": "GPL-3.0-or-later",
            "Name": T.NAME,
            "Version": T.VERSION,
            "Website": T.WEBSITE,
        },
        "X-Plasma-API": "5.0",
    }
    json.dump(meta, open(os.path.join(PLASMA, "metadata.json"), "w"), indent=4)
    with open(os.path.join(PLASMA, "plasmarc"), "w") as f:
        f.write("[Wallpaper]\ndefaultWallpaperTheme=Liquify\ndefaultFileSuffix=.png\ndefaultWidth=3840\ndefaultHeight=2160\n\n"
                "[AdaptiveTransparency]\nenabled=true\n\n"
                "[BlurBehindEffect]\nenabled=true\n\n"
                # the backdrop under glass: darker and more vivid, like Liquify's material
                f"[ContrastEffect]\nenabled=true\ncontrast={T.CONTRAST[0]}\nintensity={T.CONTRAST[1]}\nsaturation={T.CONTRAST[2]}\n")
    # No `colors` file on purpose: a Plasma Style that ships one ignores the
    # accent colour. --apply sets the Liquify colour scheme system-wide, so
    # Plasma gets the same palette, plus whatever accent you pick.


def color_scheme():
    d = os.path.join(SRC, "color-schemes")
    os.makedirs(d, exist_ok=True)
    with open(os.path.join(d, f"{T.ID}.colors"), "w") as f:
        f.write(T.color_scheme())


def main():
    if os.path.isdir(PLASMA):
        shutil.rmtree(PLASMA)
    from svg import Svg as _Svg
    _Svg.SCHEME = PLASMA_SCHEME
    plasma_meta()
    plasma_surfaces()
    tasks()
    viewitem()
    button()
    lineedit()
    plasmoidheading()
    tabbar()
    switch()
    slider()
    scrollbar()
    color_scheme()
    _Svg.SCHEME = {}          # the window decoration keeps its own fixed colours
    aurorae.build(os.path.join(SRC, "aurorae", "themes", T.ID))
    print("built", os.path.relpath(SRC, ROOT))


if __name__ == "__main__":
    main()
