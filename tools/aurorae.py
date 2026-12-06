"""The Liquify window decoration (Aurorae SVG theme, rendered natively by
KWin's Aurorae v2).

No frame: --apply sets KWin's border size to None, so the window is just its
titlebar and the app (Aurorae v2 sizes side borders from that setting, not
from the theme; at "Normal" it draws a 4 px band around every window).
Resizing still works from just outside the edge. What defines the window is
light and depth instead of a border: a one-pixel glass edge just outside the
window, and a two-layer shadow (a wide ambient one and a tight contact
shadow) that is deeper on the active window.

The titlebar is the colour scheme's Header colour, so it runs straight into
the toolbar of Breeze-styled apps. Buttons are glass beads that colour up on
the active window and show their glyph on hover."""
import math
import os
from svg import Svg, num, hexc, rect_path, clip_poly, poly_path
from frames import CELLS, cell_rects, eid, shadow_in_rect
import tokens as T

# layout (logical px). Cell edges are multiples of 4: at 125 % scaling that
# is a whole number of device pixels, so the slices never show seams.
RADIUS = 12
TITLE = 28                  # edge 5 + 18 + 5
BTN = 16
# shadow: (blur, dy, alpha active, alpha inactive)
AMBIENT = (36, 12, 0.30, 0.15)
CONTACT = (10, 3, 0.26, 0.13)
PAD_L = PAD_R = 36          # = ambient blur
PAD_T = 24                  # ambient blur - dy
PAD_B = 48                  # ambient blur + dy
EDGE_W = 0.8                # the glass edge: one device pixel at 125 %
EDGE_A = (0.10, 0.06)       # its light, active / inactive

HEADER = (28, 30, 47)
HEADER_INACTIVE = (25, 27, 43)
BODY = (25, 27, 43)         # under the app (only shows if it is late to draw)


def win_poly(x0, y0, x1, y1, r, seg=16):
    """The window outline: rounded top corners, square bottom (the app's
    contents aren't clipped, so the bottom corners stay square)."""
    pts = [(x0, y1), (x0, y0 + r)]
    for k in range(1, seg):
        a = math.radians(180 + 90 * k / seg)
        pts.append((x0 + r + r * math.cos(a), y0 + r + r * math.sin(a)))
    pts += [(x0 + r, y0), (x1 - r, y0)]
    for k in range(1, seg):
        a = math.radians(270 + 90 * k / seg)
        pts.append((x1 - r + r * math.cos(a), y0 + r + r * math.sin(a)))
    pts += [(x1, y0 + r), (x1, y1)]
    return pts


def _in(poly, cell):
    return poly_path(clip_poly(poly, cell))


def decoration(svg: Svg, prefix, ox, oy, active, maximized=False):
    """One decoration frame: the window with its titlebar, in the middle of
    its own shadow."""
    head = HEADER if active else HEADER_INACTIVE
    if maximized:
        # edge to edge: no corners, no shadow, no edge light
        L = T_ = 4
        rects = cell_rects(ox, oy, L, T_, L, T_, 16)
        for name in CELLS:
            x0, y0, x1, y1 = rects[name]
            svg.group(eid(prefix, name), x0, y0, x1 - x0, y1 - y0, f'<path d="{rect_path(x0, y0, x1, y1)}" {svg.solid(head)}/>')
        return 24 + 8, 24
    L, R = PAD_L + RADIUS, PAD_R + RADIUS
    TT = PAD_T + TITLE
    B = PAD_B + RADIUS
    W = 2 * RADIUS + 16            # canonical window size
    H = TITLE + 16 + RADIUS
    win = (ox + PAD_L, oy + PAD_T, ox + PAD_L + W, oy + PAD_T + H)
    shape = win_poly(*win, RADIUS)
    e = EDGE_W
    ring_out = win_poly(win[0] - e, win[1] - e, win[2] + e, win[3] + e, RADIUS + e)
    rects = cell_rects(ox, oy, L, TT, R, B, 16)
    title_bottom = win[1] + TITLE
    k = 0 if active else 1
    for name in CELLS:
        cell = rects[name]
        x0, y0, x1, y1 = cell
        parts = []
        for blur, dy, a_on, a_off in (AMBIENT, CONTACT):
            caster = (win[0], win[1] + dy, win[2], win[3] + dy)
            parts.append(shadow_in_rect(svg, cell, caster, RADIUS, blur, (a_on, a_off)[k], hole_poly=ring_out))
        # the glass edge: a hairline of light just outside the window
        ro, ri = _in(ring_out, cell), _in(shape, cell)
        if ro:
            parts.append(f'<path d="{ro} {ri}" fill-rule="evenodd" {svg.solid(T.WHITE, EDGE_A[k])}/>')
        # the window: titlebar over the body (the app covers the body)
        tb = (x0, y0, x1, min(y1, title_bottom))
        if tb[3] > tb[1]:
            d = _in(shape, tb)
            if d:
                parts.append(f'<path d="{d}" {svg.solid(head)}/>')
                # a soft gloss falling from the top edge
                parts.append(f'<path d="{d}" {svg.lin_user(0, win[1], 0, title_bottom, [(0, T.WHITE, 0.05 if active else 0.025), (1, T.WHITE, 0)])}/>')
        low = (x0, max(y0, title_bottom), x1, y1)
        if low[3] > low[1]:
            d = _in(shape, low)
            if d:
                parts.append(f'<path d="{d}" {svg.solid(BODY)}/>')
        svg.group(eid(prefix, name), x0, y0, x1 - x0, y1 - y0, "".join(parts))
    return L + 16 + R, TT + 16 + B


# ---------------------------------------------------------------- buttons
BEADS = {
    "close": T.RED,
    "minimize": T.AMBER,
    "maximize": T.GREEN,
    "restore": T.GREEN,
    "alldesktops": T.ACCENT,
    "keepabove": T.ACCENT,
    "keepbelow": T.ACCENT,
    "shade": T.ACCENT,
    "help": T.ACCENT,
}

GLYPHS = {
    "close": "M5.9,5.9 L10.1,10.1 M10.1,5.9 L5.9,10.1",
    "minimize": "M5.4,8 H10.6",
    "maximize": "M5.9,10.1 V7.2 M5.9,10.1 H8.8 M10.1,5.9 V8.8 M10.1,5.9 H7.2",
    "restore": "M5.4,8 H10.6",
    "alldesktops": "M8,5 V11 M5,8 H11",
    "keepabove": "M5.2,9.6 L8,6.6 L10.8,9.6",
    "keepbelow": "M5.2,6.6 L8,9.6 L10.8,6.6",
    "shade": "M5.2,9.6 L8,6.6 L10.8,9.6",
    "help": "M6.4,6.6 A1.6,1.6 0 1 1 8.6,8 Q8,8.4 8,9.2 M8,10.9 V11",
}


def _mix(a, b, t):
    return tuple(a[i] + (b[i] - a[i]) * t for i in range(3))


def button(name):
    """A bead: coloured glass, lit from above, with a fine darker rim; the
    glyph shows on hover. On an inactive window the beads go quiet (clear
    glass) until the pointer comes near."""
    s = Svg()
    col = BEADS[name]
    x = 0
    GLASS_ON = None   # marker: coloured bead
    states = (
        # state, colour (None = clear glass), brightness, glyph
        ("active", col, 1.0, False),
        ("hover", col, 1.08, True),
        ("pressed", col, 0.80, True),
        ("inactive", None, 0.14, False),
        ("hover-inactive", col, 1.0, True),
        ("pressed-inactive", col, 0.80, True),
        ("deactivated", None, 0.08, False),
        ("deactivated-inactive", None, 0.06, False),
    )
    r = 6.0
    for state, c, k, glyph in states:
        cx, cy = x + BTN / 2, BTN / 2
        body = []
        if c is None:
            body.append(f'<circle cx="{num(cx)}" cy="{num(cy)}" r="{num(r)}" {s.solid(T.WHITE, k)}/>')
            body.append(f'<circle cx="{num(cx)}" cy="{num(cy)}" r="{num(r - 0.3)}" fill="none" stroke="#ffffff" stroke-opacity="0.05" stroke-width="0.6"/>')
        else:
            base = tuple(min(255, v * k) for v in c)
            top = _mix(base, T.WHITE, 0.22)
            low = tuple(v * 0.9 for v in base)
            body.append(f'<circle cx="{num(cx)}" cy="{num(cy)}" r="{num(r)}" '
                        f'{s.lin_user(0, cy - r, 0, cy + r, [(0, top, 1), (1, low, 1)])}/>')
            # specular: a small soft highlight near the top
            body.append(f'<ellipse cx="{num(cx)}" cy="{num(cy - r * 0.48)}" rx="{num(r * 0.56)}" ry="{num(r * 0.32)}" '
                        f'{s.lin_user(0, cy - r * 0.8, 0, cy - r * 0.16, [(0, T.WHITE, 0.38), (1, T.WHITE, 0)])}/>')
            # a fine darker rim so the bead reads on any titlebar
            body.append(f'<circle cx="{num(cx)}" cy="{num(cy)}" r="{num(r - 0.3)}" fill="none" stroke="#000000" stroke-opacity="0.2" stroke-width="0.6"/>')
        if glyph:
            gd = _shift_path(GLYPHS[name], x)
            body.append(f'<path d="{gd}" fill="none" stroke="#24090f" stroke-opacity="0.68" stroke-width="1.3" '
                        f'stroke-linecap="round" stroke-linejoin="round"/>')
        s.group(f"{state}-center", x, 0, BTN, BTN, "".join(body))
        x += BTN + 8
    return s


def _shift_path(d, dx):
    import re
    toks = re.findall(r"[A-Za-z]|-?[\d.]+", d)
    out, i, cmd, idx = [], 0, None, 0
    # x/y alternate for M L H V A Q; handle per command
    while i < len(toks):
        t = toks[i]
        if t.isalpha():
            cmd = t
            out.append(t)
            i += 1
            continue
        if cmd in ("M", "L", "Q"):
            out.append(num(float(t) + dx)); out.append(toks[i + 1]); i += 2
        elif cmd == "H":
            out.append(num(float(t) + dx)); i += 1
        elif cmd == "V":
            out.append(t); i += 1
        elif cmd == "A":
            out.extend(toks[i:i + 5]); out.append(num(float(toks[i + 5]) + dx)); out.append(toks[i + 6]); i += 7
        else:
            out.append(t); i += 1
    return " ".join(out)


def build(dest):
    os.makedirs(dest, exist_ok=True)
    s = Svg()
    x = 0
    for prefix, active in (("decoration", True), ("decoration-inactive", False)):
        w, h = decoration(s, prefix, x, 0, active)
        x += w + 20
    for prefix, active in (("decoration-maximized", True), ("decoration-maximized-inactive", False)):
        w, h = decoration(s, prefix, x, 0, active, maximized=True)
        x += w + 20
    s.save(os.path.join(dest, "decoration.svg"))
    for name in BEADS:
        button(name).save(os.path.join(dest, f"{name}.svg"))
    with open(os.path.join(dest, f"{T.ID}rc"), "w") as f:
        f.write(f"""[General]
ActiveTextColor={T._c(T.TEXT)},255
InactiveTextColor=128,133,156,255
TitleAlignment=Center
TitleVerticalAlignment=Center
UseTextShadow=false
LeftButtons=XIA
RightButtons=
Shadow=true
Animation=140
ButtonGroupHover=true

[Layout]
BorderLeft=0
BorderRight=0
BorderBottom=0
TitleEdgeTop=5
TitleEdgeBottom=5
TitleEdgeLeft=10
TitleEdgeRight=10
TitleBorderLeft=12
TitleBorderRight=12
TitleHeight=18
ButtonWidth={BTN}
ButtonHeight={BTN}
ButtonSpacing=4
ButtonMarginTop=1
ExplicitButtonSpacer=8
PaddingTop={PAD_T}
PaddingBottom={PAD_B}
PaddingLeft={PAD_L}
PaddingRight={PAD_R}
TitleEdgeTopMaximized=5
TitleEdgeBottomMaximized=5
TitleEdgeLeftMaximized=10
TitleEdgeRightMaximized=10
""")
    with open(os.path.join(dest, "metadata.desktop"), "w") as f:
        f.write(f"""[Desktop Entry]
Name={T.NAME}
Comment=Borderless glass windows with bead buttons, from the Liquify music player
X-KDE-PluginInfo-Author={T.AUTHOR}
X-KDE-PluginInfo-Name={T.ID}
X-KDE-PluginInfo-Version={T.VERSION}
X-KDE-PluginInfo-Website={T.WEBSITE}
X-KDE-PluginInfo-License=GPL-3.0-or-later
X-KDE-PluginInfo-EnabledByDefault=true
""")
