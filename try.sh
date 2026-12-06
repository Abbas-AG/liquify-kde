#!/usr/bin/env bash
# Try Liquify without touching your desktop: a complete Plasma session with
# the theme, its effects and the wallpaper, running inside a window. It has
# its own throwaway settings; close the window and it is gone.
#
#   ./try.sh                 1600x1000 window
#   ./try.sh 2560x1440       another size
#   ./try.sh --check out.png headless self-test: start, screenshot, quit
set -euo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SRC="$HERE/src"
SIZE=1600x1000
CHECK=""
case "${1:-}" in
  --check) CHECK="$(realpath -m "${2:?--check needs an output .png}")" ;;
  [0-9]*x[0-9]*) SIZE="$1" ;;
  "") ;;
  *) echo "usage: $0 [WxH | --check out.png]" >&2; exit 1 ;;
esac
W=${SIZE%x*}; H=${SIZE#*x}

for c in kwin_wayland plasmashell dbus-run-session kwriteconfig6 qdbus6; do
  command -v "$c" >/dev/null 2>&1 || { echo "Missing $c: this needs a Plasma 6 installation." >&2; exit 1; }
done
KAMD=""
for p in /usr/lib/kactivitymanagerd /usr/libexec/kactivitymanagerd /usr/lib64/libexec/kactivitymanagerd \
         /usr/lib/x86_64-linux-gnu/libexec/kactivitymanagerd; do
  [ -x "$p" ] && KAMD="$p" && break
done

TMP="$(mktemp -d "${TMPDIR:-/tmp}/liquify-try.XXXXXX")"
RUN=""
trap 'rm -rf "$TMP" ${RUN:+"$RUN"}' EXIT
C="$TMP/config" D="$TMP/data"
mkdir -p "$C" "$D/plasma/desktoptheme" "$D/plasma/look-and-feel" "$D/color-schemes" "$D/aurorae/themes" \
         "$D/kwin/effects" "$D/wallpapers" "$D/konsole" "$TMP/cache"
ln -s "$SRC/plasma/desktoptheme/Liquify" "$D/plasma/desktoptheme/Liquify"
ln -s "$SRC/plasma/look-and-feel/io.github.abbas_ag.liquify" "$D/plasma/look-and-feel/"
ln -s "$SRC/color-schemes/Liquify.colors" "$D/color-schemes/"
ln -s "$SRC/aurorae/themes/Liquify" "$D/aurorae/themes/Liquify"
for e in "$SRC"/kwin/effects/*/; do ln -s "$e" "$D/kwin/effects/$(basename "$e")"; done
ln -s "$SRC/wallpapers/Liquify" "$D/wallpapers/Liquify"
ln -s "$SRC/konsole/Liquify.colorscheme" "$D/konsole/"
cat > "$D/konsole/Liquify.profile" <<EOF
[Appearance]
ColorScheme=Liquify

[General]
Name=Liquify
Parent=FALLBACK/
EOF

# your icon theme, so it feels like your desktop
ICONS=$(kreadconfig6 --file kdeglobals --group Icons --key Theme --default breeze-dark)
cp "$SRC/color-schemes/Liquify.colors" "$C/kdeglobals"
cat >> "$C/kdeglobals" <<EOF

[KDE]
widgetStyle=Breeze
AnimationDurationFactor=1
LookAndFeelPackage=io.github.abbas_ag.liquify

[Icons]
Theme=$ICONS
EOF
printf '[Theme]\nname=Liquify\n' > "$C/plasmarc"
printf '[Style]\nMenuOpacity=72\n' > "$C/breezerc"
printf '[Desktop Entry]\nDefaultProfile=Liquify.profile\n' > "$C/konsolerc"
cat > "$C/kwinrc" <<EOF
[Plugins]
blurEnabled=true
liquify_windowsEnabled=true
liquify_minimizeEnabled=true
liquify_popupsEnabled=true
liquify_liftEnabled=true
liquify_maximizeEnabled=true
liquify_focusEnabled=true
wobblywindowsEnabled=true
scaleEnabled=false
squashEnabled=false
fadingpopupsEnabled=false
maximizeEnabled=false

[Effect-wobblywindows]
AdvancedMode=true
Stiffness=24
Drag=76
MoveFactor=10
ResizeWobble=false

[org.kde.kdecoration2]
library=org.kde.kwin.aurorae.v2
theme=__aurorae__svg__Liquify
BorderSize=None
BorderSizeAuto=false
EOF
[ -e /usr/lib/qt6/plugins/org.kde.kdecoration3/org.kde.kwin.aurorae.v2.so ] || \
  sed -i 's/org.kde.kwin.aurorae.v2/org.kde.kwin.aurorae/' "$C/kwinrc"

WALL="$SRC/wallpapers/Liquify/contents/images/3840x2160.jpg"
cat > "$TMP/session.sh" <<EOF
#!/usr/bin/env bash
[ -n "$KAMD" ] && "$KAMD" >/dev/null 2>&1 &
kded6 >/dev/null 2>&1 &
sleep 1
plasmashell --no-respawn >/dev/null 2>&1 &
for i in \$(seq 40); do
  qdbus6 org.kde.plasmashell /PlasmaShell >/dev/null 2>&1 && break; sleep 0.5
done
sleep 3
qdbus6 org.kde.plasmashell /PlasmaShell org.kde.PlasmaShell.evaluateScript \
  "desktops().forEach(d => { d.wallpaperPlugin = 'org.kde.image'; d.currentConfigGroup = ['Wallpaper','org.kde.image','General']; d.writeConfig('Image', 'file://$WALL'); })" >/dev/null 2>&1
if [ -n "$CHECK" ]; then
  sleep 3
  spectacle -b -n -f -o "$CHECK" >/dev/null 2>&1
  exit 0
fi
wait
EOF
chmod +x "$TMP/session.sh"

mkdir -p "$TMP/state"
export XDG_CONFIG_HOME="$C" XDG_DATA_HOME="$D" XDG_CACHE_HOME="$TMP/cache" XDG_STATE_HOME="$TMP/state"
export KDE_FULL_SESSION=true XDG_CURRENT_DESKTOP=KDE KDE_SESSION_VERSION=6 QT_QPA_PLATFORM=wayland
if [ -n "$CHECK" ]; then
  # short path: Wayland socket paths are limited to 108 bytes
  RUN="$(mktemp -d /tmp/lqtry.XXXXXX)"; export XDG_RUNTIME_DIR="$RUN"
  unset WAYLAND_DISPLAY DISPLAY
  BACKEND=(--virtual)
else
  echo "Starting Liquify in a window (close it to quit; your desktop isn't touched)..."
  BACKEND=(--windowed)
fi
dbus-run-session -- kwin_wayland "${BACKEND[@]}" --width "$W" --height "$H" --no-lockscreen \
  --socket "liquify-try-$$" --exit-with-session "$TMP/session.sh" >"$TMP/kwin.log" 2>&1 || true
[ -n "$CHECK" ] && { [ -s "$CHECK" ] && echo "ok: $CHECK" || { echo "self-test failed" >&2; tail -20 "$TMP/kwin.log" >&2; exit 1; }; }
exit 0
