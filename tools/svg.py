"""Tiny SVG writer for KSvg/FrameSvg themes.

Every themed element is a <g id="..."> whose bounds are pinned by an
invisible rect, so KSvg measures exactly the cell we mean, and no element
carries a transform (absolute coordinates only), so Qt's boundsOnElement and
the renderer always agree.
"""
import math

def hexc(c):
    return "#%02x%02x%02x" % tuple(int(round(v)) for v in c[:3])

def num(v):
    s = ("%.3f" % v).rstrip("0").rstrip(".")
    return "0" if s in ("-0", "") else s


class Svg:
    def __init__(self):
        self.defs = []
        self.body = []
        self.w = 0.0
        self.h = 0.0
        self._ids = {}

    # ------------------------------------------------------------ paints
    # Colours listed here are painted through Plasma's colour-scheme classes,
    # so KSvg recolours them live: the accent follows System Settings.
    SCHEME = {}

    def _scheme_class(self, color):
        cls = Svg.SCHEME.get(tuple(color[:3]))
        if cls:
            self.classes = getattr(self, "classes", {})
            self.classes[cls] = color
        return cls

    def solid(self, color, alpha=1.0):
        cls = self._scheme_class(color)
        op = f' fill-opacity="{num(alpha)}"' if alpha < 1 else ""
        if cls:
            return f'class="{cls}" fill="currentColor"{op}'
        return f'fill="{hexc(color)}"{op}'

    def stroke(self, color, alpha=1.0, width=1.0):
        """stroke attributes (fill none), recoloured like solid()"""
        cls = self._scheme_class(color)
        op = f' stroke-opacity="{num(alpha)}"' if alpha < 1 else ""
        paint = f'class="{cls}" stroke="currentColor"' if cls else f'stroke="{hexc(color)}"'
        return f'fill="none" {paint}{op} stroke-width="{num(width)}"'

    def _grad(self, kind, attrs, stops):
        key = (kind, attrs, tuple(stops))
        if key in self._ids:
            return self._ids[key]
        gid = f"g{len(self._ids)}"
        self._ids[key] = gid
        st = "".join(f'<stop offset="{num(o)}" stop-color="{hexc(c)}" stop-opacity="{num(a)}"/>' for o, c, a in stops)
        self.defs.append(f'<{kind} id="{gid}" {attrs}>{st}</{kind}>')
        return gid

    def vgrad(self, stops):
        """Top-to-bottom gradient over the painted shape's own bounds."""
        return f'fill="url(#{self._grad("linearGradient", "x1=\"0\" y1=\"0\" x2=\"0\" y2=\"1\"", stops)})"'

    def hgrad(self, stops):
        return f'fill="url(#{self._grad("linearGradient", "x1=\"0\" y1=\"0\" x2=\"1\" y2=\"0\"", stops)})"'

    def lin_user(self, x1, y1, x2, y2, stops):
        a = f'gradientUnits="userSpaceOnUse" x1="{num(x1)}" y1="{num(y1)}" x2="{num(x2)}" y2="{num(y2)}"'
        return f'fill="url(#{self._grad("linearGradient", a, stops)})"'

    def radial_user(self, cx, cy, r, stops):
        a = f'gradientUnits="userSpaceOnUse" cx="{num(cx)}" cy="{num(cy)}" r="{num(r)}" fx="{num(cx)}" fy="{num(cy)}"'
        return f'fill="url(#{self._grad("radialGradient", a, stops)})"'

    # ------------------------------------------------------------ shapes
    def extend(self, x, y):
        self.w = max(self.w, x)
        self.h = max(self.h, y)

    def bounds_rect(self, x, y, w, h):
        self.extend(x + w, y + h)
        return f'<rect x="{num(x)}" y="{num(y)}" width="{num(w)}" height="{num(h)}" fill="none" stroke="none"/>'

    def group(self, gid, x, y, w, h, content):
        """An element: content pinned to exactly the (x, y, w, h) cell."""
        self.body.append(f'<g id="{gid}">{self.bounds_rect(x, y, w, h)}{content}</g>')

    def hint(self, gid, x, y, w, h):
        self.extend(x + w, y + h)
        self.body.append(f'<rect id="{gid}" x="{num(x)}" y="{num(y)}" width="{num(w)}" height="{num(h)}" fill="#ff00ff" fill-opacity="0"/>')

    def raw(self, s):
        self.body.append(s)

    def text(self):
        # FrameSvg tiles border slices unless this hint exists; ours carry
        # gradients (the rim fades down the sides), so they must stretch.
        if not any('id="hint-stretch-borders"' in b for b in self.body):
            self.hint("hint-stretch-borders", self.w + 4, 0, 2, 2)
        w, h = math.ceil(self.w + 2), math.ceil(self.h + 2)
        style = ""
        if getattr(self, "classes", None):
            # KSvg swaps this stylesheet for the current colour scheme's
            rules = " ".join(f".{c} {{ color:{hexc(v)}; }}" for c, v in sorted(self.classes.items()))
            style = f'<style type="text/css" id="current-color-scheme">{rules}</style>\n'
        return (f'<?xml version="1.0" encoding="UTF-8"?>\n'
                f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" '
                f'width="{w}" height="{h}" viewBox="0 0 {w} {h}" version="1.1">\n'
                + style + f'<defs>{"".join(self.defs)}</defs>\n' + "\n".join(self.body) + "\n</svg>\n")

    def save(self, path):
        with open(path, "w") as f:
            f.write(self.text())


def path(*cmds):
    out = []
    for c in cmds:
        if isinstance(c, str):
            out.append(c)
        else:
            out.append(num(c))
    return " ".join(out)


def rect_path(x0, y0, x1, y1):
    if x1 <= x0 or y1 <= y0:
        return ""
    return f"M{num(x0)},{num(y0)} H{num(x1)} V{num(y1)} H{num(x0)} Z"


def rrect_path(x0, y0, x1, y1, r):
    """A full rounded rectangle (clockwise)."""
    r = min(r, (x1 - x0) / 2, (y1 - y0) / 2)
    if r <= 0:
        return rect_path(x0, y0, x1, y1)
    return (f"M{num(x0)},{num(y0 + r)} A{num(r)},{num(r)} 0 0 1 {num(x0 + r)},{num(y0)} H{num(x1 - r)} "
            f"A{num(r)},{num(r)} 0 0 1 {num(x1)},{num(y0 + r)} V{num(y1 - r)} A{num(r)},{num(r)} 0 0 1 {num(x1 - r)},{num(y1)} "
            f"H{num(x0 + r)} A{num(r)},{num(r)} 0 0 1 {num(x0)},{num(y1 - r)} Z")


def shape_in_cell(cell, shape, r):
    """The part of a rounded rect `shape` (x0, y0, x1, y1, radius r) inside `cell`.

    Assumes each arc lies wholly inside one corner cell, which the frame
    builder guarantees (inset + radius <= border size)."""
    cx0, cy0, cx1, cy1 = cell
    x0, y0, x1, y1 = shape
    ix0, iy0, ix1, iy1 = max(cx0, x0), max(cy0, y0), min(cx1, x1), min(cy1, y1)
    if ix1 <= ix0 or iy1 <= iy0:
        return ""
    if r <= 0:
        return rect_path(ix0, iy0, ix1, iy1)
    has_l, has_r = cx0 <= x0 + 1e-9 and x0 + r <= cx1 + 1e-9, cx0 - 1e-9 <= x1 - r and x1 <= cx1 + 1e-9
    has_t, has_b = cy0 <= y0 + 1e-9 and y0 + r <= cy1 + 1e-9, cy0 - 1e-9 <= y1 - r and y1 <= cy1 + 1e-9
    R = num(r)
    if has_l and has_t:
        return f"M{num(x0)},{num(iy1)} V{num(y0 + r)} A{R},{R} 0 0 1 {num(x0 + r)},{num(y0)} H{num(ix1)} V{num(iy1)} Z"
    if has_r and has_t:
        return f"M{num(ix0)},{num(y0)} H{num(x1 - r)} A{R},{R} 0 0 1 {num(x1)},{num(y0 + r)} V{num(iy1)} H{num(ix0)} Z"
    if has_r and has_b:
        return f"M{num(x1)},{num(iy0)} V{num(y1 - r)} A{R},{R} 0 0 1 {num(x1 - r)},{num(y1)} H{num(ix0)} V{num(iy0)} Z"
    if has_l and has_b:
        return f"M{num(ix1)},{num(y1)} H{num(x0 + r)} A{R},{R} 0 0 1 {num(x0)},{num(y1 - r)} V{num(iy0)} H{num(ix1)} Z"
    return rect_path(ix0, iy0, ix1, iy1)


def rrect_poly(x0, y0, x1, y1, r, seg=24):
    """Polygon of a rounded rect (clockwise), arcs as fine polylines."""
    import math
    pts = []
    for cx, cy, a0 in ((x1 - r, y0 + r, -90), (x1 - r, y1 - r, 0), (x0 + r, y1 - r, 90), (x0 + r, y0 + r, 180)):
        for k in range(seg + 1):
            a = math.radians(a0 + 90 * k / seg)
            pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return pts


def clip_poly(pts, cell):
    """Sutherland-Hodgman clip of a polygon to an axis-aligned rect."""
    cx0, cy0, cx1, cy1 = cell
    def clip(pts, inside, inter):
        out = []
        for i in range(len(pts)):
            p, q = pts[i - 1], pts[i]
            if inside(q):
                if not inside(p):
                    out.append(inter(p, q))
                out.append(q)
            elif inside(p):
                out.append(inter(p, q))
        return out
    def ix(x):
        return lambda p, q: (x, p[1] + (q[1] - p[1]) * (x - p[0]) / (q[0] - p[0]))
    def iy(y):
        return lambda p, q: (p[0] + (q[0] - p[0]) * (y - p[1]) / (q[1] - p[1]), y)
    for inside, inter in ((lambda p: p[0] >= cx0, ix(cx0)), (lambda p: p[0] <= cx1, ix(cx1)),
                          (lambda p: p[1] >= cy0, iy(cy0)), (lambda p: p[1] <= cy1, iy(cy1))):
        pts = clip(pts, inside, inter)
        if not pts:
            return []
    return pts


def poly_path(pts):
    if len(pts) < 3:
        return ""
    return "M" + " L".join(f"{num(x)},{num(y)}" for x, y in pts) + " Z"
