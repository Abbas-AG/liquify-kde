"""9-slice frames, KWin shadow tiles and masks, the way KSvg's FrameSvg reads them.

Sizes are multiples of 4 on purpose: at 125 % scaling 4 logical px are 5
device px, so every cell edge lands on a whole pixel and the slices never
show seams.
"""
from svg import Svg, num, shape_in_cell, rect_path, hexc, rrect_poly, clip_poly, poly_path

CELLS = ("topleft", "top", "topright", "left", "center", "right", "bottomleft", "bottom", "bottomright")


def cell_rects(ox, oy, L, T, R, B, C):
    xs = (ox, ox + L, ox + L + C, ox + L + C + R)
    ys = (oy, oy + T, oy + T + C, oy + T + C + B)
    out = {}
    for j, row in enumerate(("top", "", "bottom")):
        for i, col in enumerate(("left", "", "right")):
            name = (row + col) or "center"
            if name == "top" or name == "bottom" or name == "left" or name == "right":
                pass
            out[name] = (xs[i], ys[j], xs[i + 1], ys[j + 1])
    return out


def eid(prefix, name):
    return f"{prefix}-{name}" if prefix else name


def frame(svg: Svg, prefix, ox, oy, L, T, R=None, B=None, C=16, inset=0.0, r=8.0,
          fill=None, rim=None, rim_w=1.0, sheen=None, glow=None, ring=None, ring_w=1.5, extra=None,
          margins=None, cells=CELLS):
    """One FrameSvg prefix.

    fill   (color, alpha)                         body of the glass
    rim    ((color, a_top), (color, a_bottom))    1 px specular edge, bright on top
    sheen  (color, alpha)                         gloss fading out across the top border
    ring   (color, alpha)                         uniform outline (focus rings)
    extra  fn(svg, name, cell_rect) -> str        anything else per cell (task indicators)
    margins (l, t, r, b)                          hint-*-margin content margins
    Returns the frame's (width, height)."""
    R = L if R is None else R
    B = T if B is None else B
    W, H = L + C + R, T + C + B
    assert inset + r <= min(L, T, R, B) + 1e-9, (prefix, inset, r, L, T, R, B)
    shape = (ox + inset, oy + inset, ox + W - inset, oy + H - inset)
    rects = cell_rects(ox, oy, L, T, R, B, C)
    for name in cells:
        cx0, cy0, cx1, cy1 = rects[name]
        parts = []
        body = shape_in_cell(rects[name], shape, r)
        if fill and body:
            parts.append(f'<path d="{body}" {svg.solid(*fill)}/>')
        if sheen and body and name.startswith("top"):
            c, a = sheen
            parts.append(f'<path d="{body}" {svg.vgrad([(0, c, a), (1, c, 0)])}/>')
        if glow and body and name.startswith("bottom"):
            c, a = glow
            parts.append(f'<path d="{body}" {svg.vgrad([(0, c, 0), (1, c, a)])}/>')
        for spec, w in ((rim, rim_w), (ring and (ring, ring), ring_w)):
            if not spec or not body:
                continue
            inner = shape_in_cell(rects[name], (shape[0] + w, shape[1] + w, shape[2] - w, shape[3] - w), max(0.0, r - w))
            if name.startswith("top"):
                paint = svg.solid(*spec[0])
            elif name.startswith("bottom"):
                paint = svg.solid(*spec[1])
            elif name == "center":
                continue
            else:
                (c0, a0), (c1, a1) = spec
                if Svg.SCHEME.get(tuple(c0[:3])) or Svg.SCHEME.get(tuple(c1[:3])):
                    # scheme-coloured (accent) rings can't ride a gradient
                    paint = svg.solid(c0, (a0 + a1) / 2)
                elif spec is rim:
                    # glass: the light runs down from the top edge and fades
                    # out along the sides, catching again toward the bottom,
                    # so the pane never reads as outlined
                    paint = svg.vgrad([(0, c0, a0 * 0.8), (0.45, c0, min(a0, a1) * 0.3), (1, c1, a1 * 0.85)])
                else:
                    paint = svg.vgrad([(0, c0, a0), (1, c1, a1)])
            parts.append(f'<path d="{body} {inner}" fill-rule="evenodd" {paint}/>')
        if extra:
            parts.append(extra(svg, name, rects[name]) or "")
        svg.group(eid(prefix, name), cx0, cy0, cx1 - cx0, cy1 - cy0, "".join(parts))
    if margins:
        hints(svg, prefix, ox + W + 4, oy, margins)
    return W, H


def hints(svg: Svg, prefix, x, y, margins, kind="hint"):
    l, t, r, b = margins
    p = f"{prefix}-{kind}" if prefix else kind
    svg.hint(f"{p}-left-margin", x, y, max(l, 1e-3), 2)
    svg.hint(f"{p}-top-margin", x, y + 4, 2, max(t, 1e-3))
    svg.hint(f"{p}-right-margin", x + 4, y, max(r, 1e-3), 2)
    svg.hint(f"{p}-bottom-margin", x + 4, y + 4, 2, max(b, 1e-3))


def mask(svg: Svg, prefix, ox, oy, L, T, R=None, B=None, C=16, inset=0.0, r=8.0):
    """The blur/contrast region: the same rounded shape, opaque."""
    return frame(svg, prefix, ox, oy, L, T, R, B, C, inset, r, fill=((0, 0, 0), 1.0))


def _profile(t):
    """Shadow falloff: 1 at the caster's edge, ~0 at the margin (a soft
    Gaussian tail, the shape of Liquify's drop shadows)."""
    import math
    if t <= 0:
        return 1.0
    return math.exp(-4.6 * t * t) * (1 - t) ** 0.6 if t < 1 else 0.0


def shadow(svg: Svg, prefix, ox, oy, r, blur, dy, alpha, C=8, color=(0, 0, 0), inset=0.0):
    """KWin shadow tiles for a frame whose rounded shape (radius r, `inset`
    in from the window edge) casts a shadow `blur` wide, `dy` lower.

    Tile layout (window coordinates, window = [0,W] x [0,H]):
      topleft     [-ml, r] x [-mt, r+dy]      top    [r, W-r] x [-mt, 0]
      bottomleft  [-ml, r] x [H+dy-r, H+mb]   bottom [r, W-r] x [H, H+mb]
      left        [-ml, 0] x [r+dy, H+dy-r]
    so every seam between tiles crosses the falloff at the same distance and
    the shadow is continuous. The window's own area is cut out, so nothing
    darkens the glass from beneath."""
    ml = mr = blur
    mt, mb = blur - dy, blur + dy
    assert mt > 0 and dy < r
    rr = r + inset  # radius measured from the window edge
    W = H = 2 * rr + C + 2 * dy
    # place the window at (wx, wy) on the canvas
    wx, wy = ox + ml, oy + mt
    stops = []
    n = 14
    R = rr + blur
    for k in range(n + 1):
        t = k / n
        stops.append(((rr + t * blur) / R, color, alpha * _profile(t)))
    inner = [(0, color, alpha), (rr / R, color, alpha)]
    # shadow-caster shape: the window shape moved down by dy
    tiles = {}
    # corners: (tile rect), radial centre
    tiles["topleft"] = ((wx - ml, wy - mt, wx + rr, wy + rr + dy), (wx + rr, wy + rr + dy))
    tiles["topright"] = ((wx + W - rr, wy - mt, wx + W + mr, wy + rr + dy), (wx + W - rr, wy + rr + dy))
    tiles["bottomleft"] = ((wx - ml, wy + H + dy - rr, wx + rr, wy + H + mb), (wx + rr, wy + H + dy - rr))
    tiles["bottomright"] = ((wx + W - rr, wy + H + dy - rr, wx + W + mr, wy + H + mb), (wx + W - rr, wy + H + dy - rr))
    window = (wx + inset, wy + inset, wx + W - inset, wy + H - inset)
    for name, (rect, (gx, gy)) in tiles.items():
        x0, y0, x1, y1 = rect
        hole = poly_path(clip_poly(rrect_poly(*window, r), rect))
        paint = svg.radial_user(gx, gy, R, inner + stops)
        svg.group(eid(prefix, name), x0, y0, x1 - x0, y1 - y0,
                  f'<path d="{rect_path(x0, y0, x1, y1)} {hole}" fill-rule="evenodd" {paint}/>')
    # sides: linear falloff away from the caster's edge
    def side(name, rect, x1, y1, x2, y2, start_inside=0.0):
        a, b, c, d = rect
        # gradient from the caster edge (offset 0) outwards
        span = ((x2 - x1) ** 2 + (y2 - y1) ** 2) ** 0.5
        st = []
        for k in range(n + 1):
            t = k / n
            st.append(((start_inside + t * blur) / (start_inside + blur), color, alpha * _profile(t)))
        st = [(0, color, alpha)] + st
        paint = svg.lin_user(x1, y1, x2, y2, st)
        svg.group(eid(prefix, name), a, b, c - a, d - b, f'<path d="{rect_path(a, b, c, d)}" {paint}/>')
    # top: caster edge at wy+dy, tile above the window edge (wy-mt .. wy)
    side("top", (wx + rr, wy - mt, wx + W - rr, wy), 0, wy + dy, 0, wy + dy - blur - dy * 0, start_inside=0)
    side("bottom", (wx + rr, wy + H, wx + W - rr, wy + H + mb), 0, wy + H + dy, 0, wy + H + dy + blur)
    side("left", (wx - ml, wy + rr + dy, wx, wy + H + dy - rr), wx, 0, wx - blur, 0)
    side("right", (wx + W, wy + rr + dy, wx + W + mr, wy + H + dy - rr), wx + W, 0, wx + W + blur, 0)
    # margins: how far the shadow reaches past the window; insets as Breeze
    hx = ox + ml + W + mr + 6
    p = f"{prefix}-hint" if prefix else "hint"
    svg.hint(f"{p}-top-margin", hx, oy, 2, mt)
    svg.hint(f"{p}-bottom-margin", hx + 4, oy, 2, mb)
    svg.hint(f"{p}-left-margin", hx, oy + mb + 4, ml, 2)
    svg.hint(f"{p}-right-margin", hx, oy + mb + 8, mr, 2)
    svg.hint(f"{p}-top-inset", hx + 8, oy, 2, mt)
    svg.hint(f"{p}-bottom-inset", hx + 12, oy, 2, mb)
    svg.hint(f"{p}-left-inset", hx, oy + mb + 12, ml, 2)
    svg.hint(f"{p}-right-inset", hx, oy + mb + 16, mr, 2)
    return ml + W + mr + 30, mt + H + mb


def shadow_in_rect(svg: Svg, rect, caster, r, blur, alpha, hole=None, hole_r=0.0, color=(0, 0, 0), n=14, hole_poly=None):
    """Paths painting the shadow of a rounded rect `caster` (x0, y0, x1, y1,
    radius r, falling off over `blur`) inside `rect`, minus the `hole` shape.

    The rect is split along the caster's corner-centre lines so each piece is
    either a corner zone (radial falloff), an edge zone (linear) or inside
    the caster (flat); neighbouring pieces meet at equal distances, so the
    result is seamless however the cells are cut."""
    X0, Y0, X1, Y1 = rect
    cx0, cy0, cx1, cy1 = caster
    xs = sorted({X0, X1, *(v for v in (cx0 + r, cx1 - r) if X0 < v < X1)})
    ys = sorted({Y0, Y1, *(v for v in (cy0 + r, cy1 - r) if Y0 < v < Y1)})
    R = r + blur
    stops = [(0, color, alpha), (r / R, color, alpha)] + [((r + t / n * blur) / R, color, alpha * _profile(t / n)) for t in range(n + 1)]
    lin = [(0, color, alpha)] + [(t / n, color, alpha * _profile(t / n)) for t in range(n + 1)]
    if hole_poly is None:
        hole_poly = rrect_poly(*hole, hole_r) if hole else None
    out = []
    for i in range(len(xs) - 1):
        for j in range(len(ys) - 1):
            a, b, c, d = xs[i], ys[j], xs[i + 1], ys[j + 1]
            mx, my = (a + c) / 2, (b + d) / 2
            left, right = mx < cx0 + r, mx > cx1 - r
            top, bottom = my < cy0 + r, my > cy1 - r
            if (left or right) and (top or bottom):
                gx = cx0 + r if left else cx1 - r
                gy = cy0 + r if top else cy1 - r
                paint = svg.radial_user(gx, gy, R, stops)
            elif left:
                paint = svg.lin_user(cx0, 0, cx0 - blur, 0, lin)
            elif right:
                paint = svg.lin_user(cx1, 0, cx1 + blur, 0, lin)
            elif top:
                paint = svg.lin_user(0, cy0, 0, cy0 - blur, lin)
            elif bottom:
                paint = svg.lin_user(0, cy1, 0, cy1 + blur, lin)
            else:
                paint = svg.solid(color, alpha)
            d_ = rect_path(a, b, c, d)
            if hole_poly:
                d_ += " " + poly_path(clip_poly(hole_poly, (a, b, c, d)))
            out.append(f'<path d="{d_}" fill-rule="evenodd" {paint}/>')
    return "".join(out)
