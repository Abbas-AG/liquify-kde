"""The README's animated title (docs/banner.svg): three glass beads hop across
the word "Liquify" and every letter gives like jelly. Plain SVG + CSS, so it
plays right inside GitHub.   python3 tools/banner.py   (needs fonttools + Inter)"""
import os
from fontTools.pens.boundsPen import BoundsPen
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTCollection

W, H, BASE, SIZE, R = 1000, 320, 202, 168, 15
BEADS = ("#8b9cff", "#b18cff", "#ff7ab8")      # the login splash's beads
HOP, LOOP = 0.40, 5.2                          # seconds
HERE = os.path.dirname(os.path.abspath(__file__))
FONTS = {f["name"].getDebugName(4): f for f in TTCollection("/usr/share/fonts/inter/Inter.ttc").fonts}


def text(font, s, size, x, baseline, track=0.0):
    """[(char, svg path, (x0, top, x1, bottom))] plus the end x."""
    font = FONTS[font]
    glyphs, cmap, k = font.getGlyphSet(), font.getBestCmap(), size / font["head"].unitsPerEm
    out = []
    for c in s:
        g = glyphs[cmap[ord(c)]]
        pen, bounds = SVGPathPen(glyphs, ntos=lambda v: f"{v:.1f}".rstrip("0").rstrip(".")), BoundsPen(glyphs)
        m = (k, 0, 0, -k, x, baseline)
        g.draw(TransformPen(pen, m)); g.draw(TransformPen(bounds, m))
        if bounds.bounds:
            out.append((c, pen.getCommands(), bounds.bounds))
        x += g.width * k + track
    return out, x


def centred(font, s, size, baseline, track=0.0):
    _, end = text(font, s, size, 0, baseline, track)
    return text(font, s, size, (W - end + track) / 2, baseline, track)[0]


def pct(t):
    return f"{min(100, 100 * t / LOOP):.2f}%"


letters = centred("Inter Display ExtraBold", "Liquify", SIZE, BASE, 1)
tag = centred("Inter Medium", "liquid glass and jelly windows for KDE Plasma 6", 25, 274, 0.3)

# where a bead touches down on each letter: the L's stem, everyone else's middle
spots = [((b[0] + 16 if c == "L" else (b[0] + b[2]) / 2), b[1] - R) for c, _, b in letters]
path = [(-60, 120)] + spots + [(W + 60, 120)]

css = [".l{transform-box:view-box}", ".b,.y{will-change:transform}"]

# letters: a hit, then a fading wobble, once per bead
wobble = ((0, 1, 1), (.05, 1.13, .80), (.14, .94, 1.09), (.23, 1.04, .95), (.32, .99, 1.02), (HOP, 1, 1))
for i, (c, d, b) in enumerate(letters):
    keys = []
    for bead in range(len(BEADS)):
        t0 = (i + 1 + bead) * HOP
        keys += [f"{pct(t0 + t)}{{transform:scale({sx},{sy})}}" for t, sx, sy in wobble[:-1 if bead < 2 else None]]
    css.append(f"@keyframes l{i}{{0%,100%{{transform:none}}{''.join(keys)}}}")
    css.append(f".l{i}{{transform-origin:{(b[0] + b[2]) / 2:.0f}px {BASE}px;animation:l{i} {LOOP}s linear infinite}}")

# beads: x runs straight, y is thrown up and falls back, squashing on landing
xs = "".join(f"{pct(k * HOP)}{{transform:translateX({x:.1f}px)}}" for k, (x, _) in enumerate(path))
css.append(f"@keyframes x{{{xs}100%{{transform:translateX({path[-1][0]}px)}}}}")
ys = []
for k in range(len(path) - 1):
    (_, y0), (_, y1) = path[k], path[k + 1]
    t, top = k * HOP, min(y0, y1) - 40
    ys.append(f"{pct(t)}{{transform:translateY({y0:.1f}px) scale(1.28,.7);animation-timing-function:ease-out}}")
    ys.append(f"{pct(t + HOP * .12)}{{transform:translateY({y0 - 12:.1f}px) scale(.9,1.12);animation-timing-function:cubic-bezier(.5,1,.89,1)}}")
    ys.append(f"{pct(t + HOP * .5)}{{transform:translateY({top:.1f}px) scale(1,1);animation-timing-function:cubic-bezier(.11,0,.5,0)}}")
    ys.append(f"{pct(t + HOP * .93)}{{transform:translateY({y1 - 8:.1f}px) scale(.92,1.1)}}")
css.append(f"@keyframes y{{{''.join(ys)}{pct((len(path) - 1) * HOP)},100%{{transform:translateY({path[-1][1]}px)}}}}")
css.append(f".b{{animation:x {LOOP}s linear infinite both}}.y{{animation:y {LOOP}s linear infinite both}}")
for i in range(len(BEADS)):
    css.append(f".d{i},.d{i} .y{{animation-delay:{i * HOP:.2f}s}}")
css.append("@media (prefers-reduced-motion:reduce){*{animation:none!important}}")

beads = ""
for i, c in enumerate(BEADS):
    rx, ry = spots[(1, 3, 4)[i]]   # parked here when motion is reduced
    beads += (f'<g class="b d{i}" transform="translate({rx:.1f} 0)"><g class="y" transform="translate(0 {ry:.1f})">'
              f'<circle r="{R}" fill="{c}"/><circle r="{R - .5}" fill="none" stroke="#fff" stroke-opacity=".4"/>'
              f'<ellipse cx="-3" cy="-7" rx="7" ry="4" fill="#fff" fill-opacity=".5"/></g></g>')

svg = f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" role="img" aria-label="Liquify: liquid glass and jelly windows for KDE Plasma 6">
<style>{"".join(css)}</style>
<defs>
<radialGradient id="a" cx=".16" cy=".1" r=".7"><stop stop-color="#4f46b8"/><stop offset="1" stop-color="#4f46b8" stop-opacity="0"/></radialGradient>
<radialGradient id="c" cx=".72" cy="1.05" r=".6"><stop stop-color="#8a3468"/><stop offset="1" stop-color="#8a3468" stop-opacity="0"/></radialGradient>
<radialGradient id="e" cx="0" cy="1.1" r=".5"><stop stop-color="#1b6570"/><stop offset="1" stop-color="#1b6570" stop-opacity="0"/></radialGradient>
<linearGradient id="t" x2="0" y2="1"><stop stop-color="#fff"/><stop offset="1" stop-color="#c3ccff"/></linearGradient>
<linearGradient id="r" x2="0" y2="1"><stop stop-color="#fff" stop-opacity=".4"/><stop offset=".5" stop-color="#fff" stop-opacity=".06"/><stop offset="1" stop-color="#fff" stop-opacity=".2"/></linearGradient>
<clipPath id="k"><rect width="{W}" height="{H}" rx="32"/></clipPath>
</defs>
<g clip-path="url(#k)"><rect width="{W}" height="{H}" fill="#1b1a33"/><rect width="{W}" height="{H}" fill="url(#a)"/><rect width="{W}" height="{H}" fill="url(#c)"/><rect width="{W}" height="{H}" fill="url(#e)"/>
<g fill="url(#t)">{"".join(f'<path class="l l{i}" d="{d}"/>' for i, (_, d, _) in enumerate(letters))}</g>
<path fill="#d5d9f2" d="{"".join(d for _, d, _ in tag)}"/>
{beads}</g>
<rect x=".75" y=".75" width="{W - 1.5}" height="{H - 1.5}" rx="31.5" fill="none" stroke="url(#r)" stroke-width="1.5"/>
</svg>
'''
open(os.path.join(HERE, "..", "docs", "banner.svg"), "w").write(svg)
