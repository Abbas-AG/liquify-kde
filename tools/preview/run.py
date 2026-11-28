#!/usr/bin/env python3
"""Render a preview sheet of the Plasma Style through KSvg (offscreen).
    python3 tools/preview/run.py out.png [background.png]"""
import json, os, subprocess, sys, tempfile
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
P = os.path.join(ROOT, "src", "plasma", "desktoptheme", "Liquify")
ICONS = "/usr/share/icons/breeze-dark/apps/48"

def main(out, bg=None):
    items = []
    tr = lambda rel: os.path.join(P, "translucent", rel)
    # panel with tasks
    px, py, pw, ph = 60, 780, 1080, 44
    items.append(dict(type="frame", path=tr("widgets/panel-background.svg"), x=px, y=py, w=pw, h=ph, glass=True,
                      shadow=dict(path=tr("widgets/panel-background.svg"), prefix="shadow")))
    icons = ["org.kde.dolphin", "firefox", "org.kde.konsole", "systemsettings", "org.kde.kate", "spotify-client", "steam", "discord"]
    states = ["focus", "normal", "normal-hover", "", "minimized", "attention", "launcher-hover", "normal"]
    for i, (ic, st) in enumerate(zip(icons, states)):
        x = px + 60 + i * 40
        if st:
            items.append(dict(type="frame", path=os.path.join(P, "widgets/tasks.svg"), prefix=st, x=x, y=py + 4, w=40, h=36))
        icon = os.path.join(ICONS, ic + ".svg")
        items.append(dict(type="none", x=x, y=py + 4, w=40, h=36, icon=icon if os.path.exists(icon) else None, iconSize=26))
    # dialog (popup) with list items
    dx, dy, dw, dh = 80, 300, 420, 420
    items.append(dict(type="frame", path=tr("dialogs/background.svg"), x=dx, y=dy, w=dw, h=dh, glass=True,
                      shadow=dict(path=tr("dialogs/background.svg"), prefix="shadow")))
    items.append(dict(type="frame", path=os.path.join(P, "widgets/plasmoidheading.svg"), prefix="header", x=dx + 8, y=dy + 8, w=dw - 16, h=52))
    items.append(dict(type="frame", path=os.path.join(P, "widgets/lineedit.svg"), prefix="base", x=dx + 20, y=dy + 16, w=dw - 40, h=34))
    for k, st in enumerate(["normal", "hover", "selected", "selected+hover", "normal"]):
        items.append(dict(type="frame", path=os.path.join(P, "widgets/viewitem.svg"), prefix=st, x=dx + 12, y=dy + 72 + k * 46, w=dw - 24, h=42, label=None))
    items.append(dict(type="frame", path=os.path.join(P, "widgets/button.svg"), prefix="normal", x=dx + 20, y=dy + dh - 56, w=110, h=34))
    items.append(dict(type="frame", path=os.path.join(P, "widgets/button.svg"), prefix="hover", x=dx + 140, y=dy + dh - 56, w=110, h=34))
    items.append(dict(type="frame", path=os.path.join(P, "widgets/button.svg"), prefix="toolbutton-hover", x=dx + 260, y=dy + dh - 56, w=34, h=34))
    # switch + slider inside a second dialog
    sx, sy = 560, 320
    items.append(dict(type="frame", path=tr("dialogs/background.svg"), x=sx, y=sy, w=340, h=200, glass=True,
                      shadow=dict(path=tr("dialogs/background.svg"), prefix="shadow")))
    sw = os.path.join(P, "widgets/switch.svg")
    for k, (pre, hx) in enumerate((("inactive", 0), ("active", 1))):
        y0 = sy + 30 + k * 40
        items.append(dict(type="svg", path=sw, element=pre + "-left", x=sx + 30, y=y0, w=10, h=20))
        items.append(dict(type="svg", path=sw, element=pre + "-center", x=sx + 40, y=y0, w=16, h=20))
        items.append(dict(type="svg", path=sw, element=pre + "-right", x=sx + 56, y=y0, w=10, h=20))
        items.append(dict(type="svg", path=sw, element="handle-shadow", x=sx + 30 + hx * 16, y=y0, w=20, h=20))
        items.append(dict(type="svg", path=sw, element="handle", x=sx + 30 + hx * 16, y=y0, w=20, h=20))
    sl = os.path.join(P, "widgets/slider.svg")
    items.append(dict(type="frame", path=sl, prefix="groove", x=sx + 30, y=sy + 130, w=260, h=4))
    items.append(dict(type="frame", path=sl, prefix="groove-highlight", x=sx + 30, y=sy + 130, w=150, h=4))
    items.append(dict(type="svg", path=sl, element="horizontal-slider-shadow", x=sx + 170, y=sy + 122, w=20, h=22))
    items.append(dict(type="svg", path=sl, element="horizontal-slider-handle", x=sx + 170, y=sy + 122, w=20, h=20))
    # tooltip
    items.append(dict(type="frame", path=tr("widgets/tooltip.svg"), x=600, y=600, w=220, h=60, glass=True,
                      shadow=dict(path=tr("widgets/tooltip.svg"), prefix="shadow")))
    spec = dict(width=1200, height=900, background=bg, items=items)
    with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as f:
        json.dump(spec, f)
    env = dict(os.environ, QML_XHR_ALLOW_FILE_READ="1", QT_QPA_PLATFORM="offscreen")
    r = subprocess.run(["qml6", os.path.join(os.path.dirname(os.path.abspath(__file__)), "preview.qml"), "--", f.name, out],
                       env=env, capture_output=True, text=True, timeout=60)
    os.unlink(f.name)
    errs = [l for l in r.stderr.splitlines() if "warning" in l.lower() or "error" in l.lower()]
    print("\n".join(errs[:20]) or "ok", "->", out)

if __name__ == "__main__":
    main(*sys.argv[1:])
