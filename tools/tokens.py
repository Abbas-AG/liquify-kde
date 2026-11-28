"""Design tokens, taken from Liquify's ui/theme.slint so the desktop and the
app read as one material."""

ID = "Liquify"
NAME = "Liquify"
VERSION = "1.1.0"
AUTHOR = "Abbas-AG"
WEBSITE = "https://github.com/Abbas-AG/liquify-kde"
DESCRIPTION = "Liquid glass for Plasma: frosted surfaces, soft light and springy motion, from the Liquify music player."

WHITE = (255, 255, 255)
BLACK = (0, 0, 0)
BASE = (22, 24, 38)          # Liquify State.base  #161826
ACCENT = (139, 156, 255)     # Liquify State.accent #8b9cff
ACCENT_HOVER = (163, 176, 255)
AMBER = (255, 199, 100)
GREEN = (95, 211, 141)
RED = (255, 107, 122)        # Liquify danger #ff6b7a
TEXT = (238, 240, 248)
TEXT_2 = (170, 175, 196)
KNOB = (246, 247, 252)

# the tint glass is drawn with (over KWin's blur + contrast)
GLASS = (18, 20, 33)
GLASS_SOLID = (25, 27, 43)


def rim(k=1.0):
    """The specular edge, iOS-style: bright along the top, catching light
    again along the bottom, dimmer down the sides."""
    return ((WHITE, min(1.0, 0.24 * k)), (WHITE, min(1.0, 0.11 * k)))


RIM = rim()
SHEEN = (WHITE, 0.05)          # gloss fading down from the top edge
GLOW = (WHITE, 0.035)          # light gathering toward the bottom edge (lensing)

# contrast, intensity, saturation of the backdrop under glass: clearer and
# more vivid than a frosted pane, darkened just enough to keep text legible
CONTRAST = (1.05, 0.72, 1.9)

# surfaces: border (cell) size, corner radius, content margin, fill alpha with
# and without blur, shadow (blur, dy, alpha)
SURFACES = {
    "dialog": dict(border=16, radius=14, margin=8, alpha=0.94, alpha_blur=0.40, shadow=(24, 8, 0.36)),
    "panel": dict(border=16, radius=16, margin=4, alpha=0.92, alpha_blur=0.30, shadow=(20, 6, 0.28)),
    "tooltip": dict(border=12, radius=10, margin=8, alpha=0.95, alpha_blur=0.52, shadow=(16, 4, 0.30)),
    "widget": dict(border=20, radius=18, margin=12, alpha=0.90, alpha_blur=0.38, shadow=None),
}


def _c(rgb):
    return ",".join(str(v) for v in rgb)


def color_scheme(for_plasma=False):
    """A KDE colour scheme (kdeglobals format)."""
    window, view, button, header, tooltip, comp = (25, 27, 43), (20, 22, 35), (35, 38, 58), (28, 30, 47), (29, 32, 50), (18, 20, 32)
    sel = ACCENT
    fg = dict(ForegroundNormal=TEXT, ForegroundInactive=TEXT_2, ForegroundActive=ACCENT_HOVER, ForegroundLink=ACCENT,
              ForegroundVisited=(179, 156, 255), ForegroundNegative=RED, ForegroundNeutral=AMBER, ForegroundPositive=GREEN)
    deco = dict(DecorationFocus=ACCENT, DecorationHover=ACCENT_HOVER)

    def group(name, bg, alt, fgover=None, selfg=False):
        lines = [f"[{name}]", f"BackgroundNormal={_c(bg)}", f"BackgroundAlternate={_c(alt)}"]
        for k, v in deco.items():
            lines.append(f"{k}={_c(v)}")
        f = dict(fg)
        if fgover:
            f.update(fgover)
        for k, v in f.items():
            lines.append(f"{k}={_c(v)}")
        return "\n".join(lines) + "\n"

    def mix(a, b, t):
        return tuple(round(a[i] + (b[i] - a[i]) * t) for i in range(3))

    parts = [
        "[ColorEffects:Disabled]\nColor=56,56,56\nColorAmount=0\nColorEffect=0\nContrastAmount=0.65\nContrastEffect=1\nIntensityAmount=0.1\nIntensityEffect=2\n",
        "[ColorEffects:Inactive]\nChangeSelectionColor=true\nColor=112,111,110\nColorAmount=0.025\nColorEffect=2\nContrastAmount=0.1\nContrastEffect=2\nEnable=false\nIntensityAmount=0\nIntensityEffect=0\n",
        group("Colors:Button", button, mix(button, sel, 0.2)),
        group("Colors:Complementary", comp, mix(comp, sel, 0.2)),
        group("Colors:Header", header, (25, 27, 43)),
        group("Colors:Header][Inactive", (25, 27, 43), (25, 27, 43)),
        group("Colors:Selection", sel, mix(sel, BASE, 0.15),
              dict(ForegroundNormal=(11, 12, 18), ForegroundInactive=(40, 44, 70), ForegroundActive=(11, 12, 18),
                   ForegroundLink=(20, 26, 80), ForegroundVisited=(50, 30, 110))),
        group("Colors:Tooltip", tooltip, mix(tooltip, sel, 0.1)),
        group("Colors:View", view, (24, 26, 40)),
        group("Colors:Window", window, (30, 32, 50)),
        f"[General]\nColorScheme={ID}\nName={NAME}\nshadeSortColumn=true\n",
        "[KDE]\ncontrast=4\n",
        f"[WM]\nactiveBackground={_c(header)}\nactiveBlend={_c(TEXT)}\nactiveForeground={_c(TEXT)}\n"
        f"inactiveBackground={_c(window)}\ninactiveBlend={_c(TEXT_2)}\ninactiveForeground={_c((128, 133, 156))}\n",
    ]
    return "\n".join(parts)
