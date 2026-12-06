#!/usr/bin/env bash
# Liquify for KDE Plasma 6: install, apply, revert, uninstall.
#
#   ./install.sh               install the theme files (nothing changes yet)
#   ./install.sh --apply       install and switch your desktop to Liquify
#   ./install.sh --revert      put back exactly what --apply changed
#   ./install.sh --uninstall   revert, then remove the theme files
#
# Everything goes to your home folder (~/.local/share); no root needed.
# --apply remembers the previous value of every setting it touches, so
# --revert restores them one by one and leaves your other settings alone.
set -euo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SRC="$HERE/src"
DATA="${XDG_DATA_HOME:-$HOME/.local/share}"
STATE="$DATA/liquify-kde"
BACKUP="$STATE/previous-settings"
MANIFEST="$STATE/installed-files"
LNF="io.github.abbas_ag.liquify"
UNSET="__liquify_unset__"

say() { printf '\033[1;38;2;139;156;255m::\033[0m %s\n' "$*"; }
warn() { printf '\033[1;33m!!\033[0m %s\n' "$*" >&2; }
die() { printf '\033[1;31m!!\033[0m %s\n' "$*" >&2; exit 1; }

[ "$(id -u)" -ne 0 ] || die "Run this as your normal user, not root."
[ -d "$SRC" ] || die "Can't find $SRC: run this from the liquify-kde folder."

need() { command -v "$1" >/dev/null 2>&1 || die "Missing '$1' (part of Plasma 6). Is this a Plasma 6 session?"; }

# ------------------------------------------------------------------ files
# source (in src/) -> destination (under $DATA)
PARTS=(
  "plasma/desktoptheme/Liquify"
  "plasma/look-and-feel/$LNF"
  "color-schemes/Liquify.colors"
  "aurorae/themes/Liquify"
  "kwin/effects/liquify_windows"
  "kwin/effects/liquify_minimize"
  "kwin/effects/liquify_popups"
  "kwin/effects/liquify_lift"
  "kwin/effects/liquify_maximize"
  "kwin/effects/liquify_focus"
  "wallpapers/Liquify"
  "konsole/Liquify.colorscheme"
)

install_files() {
  mkdir -p "$STATE"
  : > "$MANIFEST.tmp"
  for p in "${PARTS[@]}"; do
    local from="$SRC/$p" to="$DATA/$p"
    [ -e "$from" ] || die "Missing $from"
    mkdir -p "$(dirname "$to")"
    rm -rf "$to"
    cp -r "$from" "$to"
    echo "$to" >> "$MANIFEST.tmp"
  done
  mv "$MANIFEST.tmp" "$MANIFEST"
  # KWin and Plasma cache theme SVGs: drop the stale copies of ours
  local cache="${XDG_CACHE_HOME:-$HOME/.cache}"
  rm -rf "$cache"/plasma-svgelements-Liquify* "$cache"/ksvg-elements-Liquify* \
         "$cache"/plasma_theme_Liquify*.kcache 2>/dev/null || true
  say "Installed to $DATA"
}

remove_files() {
  if [ -f "$MANIFEST" ]; then
    while IFS= read -r f; do
      case "$f" in "$DATA"/*) rm -rf "$f" ;; esac
    done < "$MANIFEST"
  else
    for p in "${PARTS[@]}"; do rm -rf "$DATA/$p"; done
  fi
  rm -rf "$STATE"
  say "Removed the theme files"
}

# ------------------------------------------------------------------ settings
# file|group[/subgroup]|key  for every key --apply sets directly
KEYS=(
  "kdeglobals|KDE|widgetStyle"
  "kdeglobals|KDE|LookAndFeelPackage"
  "kwinrc|org.kde.kdecoration2|library"
  "kwinrc|org.kde.kdecoration2|theme"
  "kwinrc|org.kde.kdecoration2|BorderSize"
  "kwinrc|org.kde.kdecoration2|BorderSizeAuto"
  "ksplashrc|KSplash|Engine"
  "ksplashrc|KSplash|Theme"
  "kwinrc|Plugins|liquify_windowsEnabled"
  "kwinrc|Plugins|liquify_minimizeEnabled"
  "kwinrc|Plugins|liquify_popupsEnabled"
  "kwinrc|Plugins|liquify_liftEnabled"
  "kwinrc|Plugins|liquify_maximizeEnabled"
  "kwinrc|Plugins|liquify_focusEnabled"
  "kwinrc|Plugins|scaleEnabled"
  "kwinrc|Plugins|fadeEnabled"
  "kwinrc|Plugins|glideEnabled"
  "kwinrc|Plugins|squashEnabled"
  "kwinrc|Plugins|magiclampEnabled"
  "kwinrc|Plugins|fadingpopupsEnabled"
  "kwinrc|Plugins|maximizeEnabled"
  "kwinrc|Plugins|blurEnabled"
  "kwinrc|Effect-wobblywindows|AdvancedMode"
  "kwinrc|Effect-wobblywindows|Stiffness"
  "kwinrc|Effect-wobblywindows|Drag"
  "kwinrc|Effect-wobblywindows|MoveFactor"
  "kwinrc|Effect-wobblywindows|ResizeWobble"
  "breezerc|Style|MenuOpacity"
)

read_key() {   # file group key -> value or $UNSET
  kreadconfig6 --file "$1" --group "$2" --key "$3" --default "$UNSET"
}

write_key() {  # file group key value  ($UNSET deletes the key)
  if [ "$4" = "$UNSET" ]; then
    kwriteconfig6 --file "$1" --group "$2" --key "$3" --delete
  else
    kwriteconfig6 --file "$1" --group "$2" --key "$3" "$4"
  fi
}

save_previous() {
  mkdir -p "$STATE"
  if [ ! -f "$BACKUP" ]; then
    {
      echo "colorscheme=$(read_key kdeglobals General ColorScheme)"
      echo "desktoptheme=$(read_key plasmarc Theme name)"
    } > "$BACKUP"
    say "Saving your current settings to $BACKUP"
  else
    say "Keeping your original settings from the first --apply ($BACKUP)"
  fi
  # add any key this version touches that the backup doesn't have yet; an
  # earlier version never changed those, so their current value is still yours
  local k f g key
  for k in "${KEYS[@]}"; do
    IFS='|' read -r f g key <<< "$k"
    grep -q "^$f|$g|$key=" "$BACKUP" || printf '%s|%s|%s=%s\n' "$f" "$g" "$key" "$(read_key "$f" "$g" "$key")" >> "$BACKUP"
  done
}

kwin_effects() { # method args...  (org.kde.kwin.Effects on the running KWin)
  if command -v qdbus6 >/dev/null 2>&1; then
    qdbus6 org.kde.KWin /Effects "org.kde.kwin.Effects.$1" "${@:2}" 2>/dev/null || true
  else
    dbus-send --session --print-reply=literal --dest=org.kde.KWin /Effects "org.kde.kwin.Effects.$1" \
      ${2:+string:"$2"} 2>/dev/null | sed 's/^ *//' || true
  fi
}

# KWin reads [Plugins] only at login; switch the running session over too
sync_effect() { # id should-be-on(true|false)
  local loaded
  loaded=$(kwin_effects isEffectLoaded "$1")
  if [ "$2" = true ] && [ "$loaded" != true ]; then
    kwin_effects loadEffect "$1" >/dev/null
  elif [ "$2" != true ] && [ "$loaded" = true ]; then
    kwin_effects unloadEffect "$1" >/dev/null
  fi
}

# load a Liquify effect; only if it runs, unload the stock ones it replaces
live_swap() { # liquify-id replaced-id...
  sync_effect "$1" true
  if [ "$(kwin_effects isEffectLoaded "$1")" = true ]; then
    local e
    for e in "${@:2}"; do sync_effect "$e" false; done
    return 0
  fi
  return 1
}

# KWin's own defaults for the effects --apply switches
effect_default() {
  case "$1" in scale|squash|fadingpopups|maximize|blur) echo true ;; *) echo false ;; esac
}

reload_kwin() {
  if command -v qdbus6 >/dev/null 2>&1; then
    qdbus6 org.kde.KWin /KWin reconfigure >/dev/null 2>&1 || true
  else
    dbus-send --session --type=method_call --dest=org.kde.KWin /KWin org.kde.KWin.reconfigure >/dev/null 2>&1 || true
  fi
}

apply() {
  need kreadconfig6; need kwriteconfig6; need plasma-apply-colorscheme; need plasma-apply-desktoptheme
  save_previous

  plasma-apply-colorscheme Liquify >/dev/null || warn "Couldn't apply the colour scheme"
  if [ "$(read_key plasmarc Theme name)" = Liquify ]; then
    # already Liquify: Plasma would keep the old SVGs it has loaded, so hop
    # to the default style and straight back to load the new ones
    plasma-apply-desktoptheme default >/dev/null 2>&1 || true
    sleep 1
  fi
  plasma-apply-desktoptheme Liquify >/dev/null || warn "Couldn't apply the Plasma Style"
  kwriteconfig6 --file kdeglobals --group KDE --key widgetStyle Breeze
  kwriteconfig6 --file kdeglobals --group KDE --key LookAndFeelPackage "$LNF"

  # window decoration: Aurorae's native renderer when this Plasma has it
  local lib=org.kde.kwin.aurorae
  for d in /usr/lib/qt6/plugins/org.kde.kdecoration3 /usr/lib64/qt6/plugins/org.kde.kdecoration3 \
           /usr/lib/x86_64-linux-gnu/qt6/plugins/org.kde.kdecoration3; do
    [ -e "$d/org.kde.kwin.aurorae.v2.so" ] && lib=org.kde.kwin.aurorae.v2
  done
  if [ "$(read_key kwinrc org.kde.kdecoration2 theme)" = "__aurorae__svg__Liquify" ]; then
    # already Liquify: Aurorae keeps the old theme layout cached for the
    # life of KWin, so switch to Breeze for a moment to make it reload
    kwriteconfig6 --file kwinrc --group org.kde.kdecoration2 --key library org.kde.breeze
    kwriteconfig6 --file kwinrc --group org.kde.kdecoration2 --key theme Breeze
    reload_kwin
    sleep 1
  fi
  kwriteconfig6 --file kwinrc --group org.kde.kdecoration2 --key library "$lib"
  kwriteconfig6 --file kwinrc --group org.kde.kdecoration2 --key theme "__aurorae__svg__Liquify"
  # no frame round the window (Aurorae v2 takes side borders from this
  # setting, not the theme): resizing still works from just outside the edge
  kwriteconfig6 --file kwinrc --group org.kde.kdecoration2 --key BorderSize None
  kwriteconfig6 --file kwinrc --group org.kde.kdecoration2 --key BorderSizeAuto false

  kwriteconfig6 --file ksplashrc --group KSplash --key Engine KSplashQML
  kwriteconfig6 --file ksplashrc --group KSplash --key Theme "$LNF"

  # motion: Liquify's effects in, the ones they replace out (KWin only
  # enforces "one open/close effect" in System Settings, not in the file)
  for e in liquify_windows liquify_minimize liquify_popups liquify_lift liquify_maximize liquify_focus blur; do
    kwriteconfig6 --file kwinrc --group Plugins --key "${e}Enabled" true
  done
  for e in scale fade glide squash magiclamp fadingpopups maximize; do
    kwriteconfig6 --file kwinrc --group Plugins --key "${e}Enabled" false
  done

  # Wobbly Windows, if you use it: jelly that keeps up with the pointer
  # (stiffer springs, a little less drag) and no wobble while resizing
  kwriteconfig6 --file kwinrc --group Effect-wobblywindows --key AdvancedMode true
  kwriteconfig6 --file kwinrc --group Effect-wobblywindows --key Stiffness 24
  kwriteconfig6 --file kwinrc --group Effect-wobblywindows --key Drag 76
  kwriteconfig6 --file kwinrc --group Effect-wobblywindows --key MoveFactor 10
  kwriteconfig6 --file kwinrc --group Effect-wobblywindows --key ResizeWobble false

  # frosted app menus (Breeze widget style draws them translucent, KWin blurs)
  kwriteconfig6 --file breezerc --group Style --key MenuOpacity 72

  reload_kwin
  # Switch the running session over. KWin only discovers newly installed
  # effects at login, so a stock effect is only switched off once the
  # Liquify effect replacing it is really running: never no animation.
  sync_effect blur true
  # effects that are already running keep their old code until reloaded
  local e
  for e in liquify_windows liquify_minimize liquify_popups liquify_lift liquify_maximize liquify_focus; do
    if [ "$(kwin_effects isEffectLoaded "$e")" = true ]; then
      kwin_effects unloadEffect "$e" >/dev/null
      kwin_effects loadEffect "$e" >/dev/null
    fi
  done
  local pending=0
  live_swap liquify_windows scale fade glide || pending=1
  live_swap liquify_minimize squash magiclamp || pending=1
  live_swap liquify_popups fadingpopups || pending=1
  live_swap liquify_lift || pending=1
  live_swap liquify_maximize maximize || pending=1
  live_swap liquify_focus || pending=1
  kwin_effects reconfigureEffect wobblywindows >/dev/null
  say "Liquify is on. Apps started before now pick up the frosted menus when you reopen them;"
  say "the login splash shows from your next login. Undo any time with: ./install.sh --revert"
  if [ "$pending" = 1 ]; then
    warn "KWin finds new effects when you log in: log out and back in once to start Liquify's"
    warn "animations (your current ones keep running until then)."
  fi
  local f
  f=$(kreadconfig6 --file kdeglobals --group KDE --key AnimationDurationFactor --default 1)
  if awk "BEGIN{exit !($f < 0.5 && $f > 0)}"; then
    warn "Your global animation speed is very fast (factor $f). Liquify's window effects use their own"
    warn "timing, but Plasma's own animations (panel popups, hovers) follow that slider in"
    warn "System Settings > General Behavior > Animation speed."
  fi
}

revert() {
  need kreadconfig6; need kwriteconfig6
  [ -f "$BACKUP" ] || { warn "Nothing to revert: --apply hasn't been run (or was already reverted)."; return 0; }
  local cs dt
  cs=$(sed -n 's/^colorscheme=//p' "$BACKUP")
  dt=$(sed -n 's/^desktoptheme=//p' "$BACKUP")
  while IFS= read -r line; do
    case "$line" in colorscheme=*|desktoptheme=*|"") continue ;; esac
    local spec="${line%%=*}" val="${line#*=}"
    IFS='|' read -r f g key <<< "$spec"
    write_key "$f" "$g" "$key" "$val"
  done < "$BACKUP"
  if [ -n "$cs" ] && [ "$cs" != "$UNSET" ]; then
    plasma-apply-colorscheme "$cs" >/dev/null 2>&1 || warn "Couldn't re-apply colour scheme '$cs'"
  else
    plasma-apply-colorscheme BreezeLight >/dev/null 2>&1 || true
  fi
  if [ -n "$dt" ] && [ "$dt" != "$UNSET" ]; then
    plasma-apply-desktoptheme "$dt" >/dev/null 2>&1 || warn "Couldn't re-apply Plasma Style '$dt'"
  else
    plasma-apply-desktoptheme default >/dev/null 2>&1 || true
  fi
  reload_kwin
  for e in liquify_windows liquify_minimize liquify_popups liquify_lift liquify_maximize liquify_focus; do
    sync_effect "$e" false
  done
  for e in scale fade glide squash magiclamp fadingpopups maximize blur; do
    local v
    v=$(read_key kwinrc Plugins "${e}Enabled")
    [ "$v" = "$UNSET" ] && v=$(effect_default "$e")
    sync_effect "$e" "$v"
  done
  kwin_effects reconfigureEffect wobblywindows >/dev/null
  rm -f "$BACKUP"
  say "Your previous look and effects are back."
}

case "${1:-}" in
  "") install_files
      say "Pick the pieces in System Settings, or run ./install.sh --apply to switch everything." ;;
  --apply) install_files; apply ;;
  --revert) revert ;;
  --uninstall) revert; remove_files ;;
  -h|--help) sed -n '2,11p' "$0" | sed 's/^# \{0,1\}//' ;;
  *) die "Unknown option '$1' (try --help)" ;;
esac
