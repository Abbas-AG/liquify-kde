"""The Liquify window decoration (Aurorae SVG theme, rendered natively by
KWin's Aurorae v2).

The titlebar is the colour scheme's Header colour, so it runs straight into
the toolbar of Breeze-styled apps; a thin specular rim lights its top edge
like Liquify's glass. Buttons are glass beads that colour up when the window
is active and show their glyph on hover."""
import os
from svg import Svg, num, hexc, rect_path
from frames import frame, shadow_in_rect, CELLS, cell_rects, eid
from svg import shape_in_cell
import tokens as T

# layout (logical px; multiples of 4 where it matters for 125 % scaling)
PAD_L = PAD_R = 24          # shadow reach: a tight, soft halo
PAD_T, PAD_B = 20, 28       # shadow is 4 px lower
SH_BLUR, SH_DY = 24, 4
RADIUS = 12
TITLE = 32                  # edge 6 + 20 + 6
BORDER = 1
BTN = 16

HEADER = (28, 30, 47)
HEADER_INACTIVE = (25, 27, 43)
EDGE = (36, 38, 57)             # 1 px side/bottom resize edge: a barely-there hairline
EDGE_INACTIVE = (31, 33, 50)


def decoration(svg: Svg, prefix, ox, oy, active, maximized=False):
    """One decoration frame: the window with its titlebar, in the middle of
    its own shadow."""
    head = HEADER if active else HEADER_INACTIVE
    edge = EDGE if active else EDGE_INACTIVE
    rim_a = 0.13 if active else 0.06
    sh_a = 0.36 if active else 0.20
    if maximized:
        # no corners, no shadow: a flat strip the height of the titlebar
        L = T_ = 4
        rects = cell_rects(ox, oy, L, T_, L, T_, 16)
        for name in CELLS:
            x0, y0, x1, y1 = rects[name]
            svg.group(eid(prefix, name), x0, y0, x1 - x0, y1 - y0, f'<path d="{rect_path(x0, y0, x1, y1)}" {svg.solid(head)}/>')
        return 24 + 8, 24
    L = PAD_L + RADIUS
    R = PAD_R + RADIUS
    TT = PAD_T + TITLE
    B = PAD_B + RADIUS
    W = 2 * RADIUS + 16            # canonical window size
    H = TITLE + 16 + RADIUS
    win = (ox + PAD_L, oy + PAD_T, ox + PAD_L + W, oy + PAD_T + H)
    caster = (win[0], win[1] + SH_DY, win[2], win[3] + SH_DY)
    rects = cell_rects(ox, oy, L, TT, R, B, 16)
    title_bottom = win[1] + TITLE
    for name in CELLS:
        cell = rects[name]
        x0, y0, x1, y1 = cell
        parts = [shadow_in_rect(svg, cell, caster, RADIUS, SH_BLUR, sh_a, hole=win, hole_r=RADIUS)]
        # the window: titlebar (rounded top) over a 1 px border
        body = _win_shape_in_cell(cell, win)
        if body:
            tb = (x0, y0, x1, min(y1, title_bottom))
            if tb[3] > tb[1]:
                d = _win_shape_in_cell(tb, win)
                if d:
                    parts.append(f'<path d="{d}" {svg.solid(head)}/>')
            lower = (x0, max(y0, title_bottom), x1, y1)
            if lower[3] > lower[1]:
                d = _win_shape_in_cell(lower, win)
                if d:
                    parts.append(f'<path d="{d}" {svg.solid(edge)}/>')
            # specular rim along the top and down the titlebar's sides
            if name.startswith("top"):
                inner = (win[0] + 1, win[1] + 1, win[2] - 1, win[3] + 50)
                outer_d = _win_shape_in_cell((x0, y0, x1, min(y1, title_bottom)), win)
                inner_d = shape_in_cell((x0, y0, x1, min(y1, title_bottom)), inner, RADIUS - 1)
                parts.append(f'<path d="{outer_d} {inner_d}" fill-rule="evenodd" {svg.solid(T.WHITE, rim_a)}/>')
        svg.group(eid(prefix, name), x0, y0, x1 - x0, y1 - y0, "".join(parts))
    return L + 16 + R, TT + 16 + B


def _win_shape_in_cell(cell, win):
    """Window shape: rounded top corners, square bottom corners."""
    x0, y0, x1, y1 = win
    cx0, cy0, cx1, cy1 = cell
    # split the window into its top band (rounded) and the rest (square)
    out = []
    top = shape_in_cell(cell, (x0, y0, x1, y0 + 2 * RADIUS + 4), RADIUS) if cy0 < y0 + RADIUS else ""
    if top:
        # keep only the part above y0 + RADIUS from the rounded shape
        band = (cx0, cy0, cx1, min(cy1, y0 + RADIUS))
        top = shape_in_cell(band, (x0, y0, x1, y0 + 2 * RADIUS + 4), RADIUS) if band[3] > band[1] else ""
        if top:
            out.append(top)
    ry0 = max(cy0, y0 + RADIUS, y0)
    rect = (max(cx0, x0), ry0, min(cx1, x1), min(cy1, y1))
    if rect[2] > rect[0] and rect[3] > rect[1]:
        out.append(rect_path(*rect))
    return " ".join(out)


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
    "close": "M5.4,5.4 L10.6,10.6 M10.6,5.4 L5.4,10.6",
    "minimize": "M5,8 H11",
    "maximize": "M5.6,10.4 V6.6 A1,1 0 0 1 6.6,5.6 H10.4 M10.4,5.6 L5.6,10.4",
    "restore": "M5.2,8 H10.8",
    "alldesktops": "M8,5 V11 M5,8 H11",
    "keepabove": "M5.2,9.6 L8,6.6 L10.8,9.6",
    "keepbelow": "M5.2,6.6 L8,9.6 L10.8,6.6",
    "shade": "M5.2,9.6 L8,6.6 L10.8,9.6",
    "help": "M6.4,6.6 A1.6,1.6 0 1 1 8.6,8 Q8,8.4 8,9.2 M8,10.9 V11",
}


def button(name):
    """A bead: coloured glass with a highlight; the glyph shows on hover."""
    s = Svg()
    col = BEADS[name]
    x = 0
    states = (
        ("active", col, 0.92, False, 1.0),
        ("hover", col, 1.0, True, 1.0),
        ("pressed", tuple(v * 0.78 for v in col), 1.0, True, 0.96),
        ("inactive", (255, 255, 255), 0.16, False, 1.0),
        ("hover-inactive", col, 0.9, True, 1.0),
        ("pressed-inactive", tuple(v * 0.78 for v in col), 1.0, True, 0.96),
        ("deactivated", (255, 255, 255), 0.10, False, 1.0),
        ("deactivated-inactive", (255, 255, 255), 0.07, False, 1.0),
    )
    for state, c, a, glyph, k in states:
        cx = cy = BTN / 2
        r = 6.5 * k
        body = [f'<circle cx="{num(x + cx)}" cy="{num(cy)}" r="{num(r)}" {s.solid(c, a)}/>']
        # glass: a soft top highlight and a darker lower rim
        body.append(f'<ellipse cx="{num(x + cx)}" cy="{num(cy - r * 0.42)}" rx="{num(r * 0.62)}" ry="{num(r * 0.36)}" '
                    f'{s.vgrad([(0, T.WHITE, 0.42 if a > 0.5 else 0.10), (1, T.WHITE, 0.0)])}/>')
        body.append(f'<circle cx="{num(x + cx)}" cy="{num(cy)}" r="{num(r - 0.4)}" fill="none" stroke="#000000" stroke-opacity="{num(0.22 if a > 0.5 else 0.10)}" stroke-width="0.8"/>')
        if glyph:
            g = GLYPHS[name]
            # glyph coordinates are in a 16 px box
            gd = _shift_path(g, x)
            body.append(f'<path d="{gd}" fill="none" stroke="#1a0a10" stroke-opacity="0.72" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"/>')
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
Animation=160

[Layout]
BorderLeft={BORDER}
BorderRight={BORDER}
BorderBottom={BORDER}
TitleEdgeTop=6
TitleEdgeBottom=6
TitleEdgeLeft=12
TitleEdgeRight=12
TitleBorderLeft=12
TitleBorderRight=12
TitleHeight=20
ButtonWidth={BTN}
ButtonHeight={BTN}
ButtonSpacing=6
ButtonMarginTop=2
ExplicitButtonSpacer=8
PaddingTop={PAD_T}
PaddingBottom={PAD_B}
PaddingLeft={PAD_L}
PaddingRight={PAD_R}
TitleEdgeTopMaximized=6
TitleEdgeBottomMaximized=6
TitleEdgeLeftMaximized=12
TitleEdgeRightMaximized=12
""")
    with open(os.path.join(dest, "metadata.desktop"), "w") as f:
        f.write(f"""[Desktop Entry]
Name={T.NAME}
Comment=Glass titlebar with bead buttons, from the Liquify music player
X-KDE-PluginInfo-Author={T.AUTHOR}
X-KDE-PluginInfo-Name={T.ID}
X-KDE-PluginInfo-Version={T.VERSION}
X-KDE-PluginInfo-Website={T.WEBSITE}
X-KDE-PluginInfo-License=GPL-3.0-or-later
X-KDE-PluginInfo-EnabledByDefault=true
""")
