# Liquify for KDE Plasma

Liquid glass for Plasma 6: clear, vivid glass that catches light along its edges, and springy, jelly-like motion. It's the look and feel of the [Liquify](https://github.com/Abbas-AG/liquify) music player, applied to the whole desktop.

![Liquify desktop](docs/screenshots/desktop.png)

## What's in it

| Part | What you get |
| --- | --- |
| **Plasma Style** | A floating glass capsule panel, and popups and tooltips in clear, iOS-style glass: the backdrop shows through, blurred and vivid, and light catches the top edge and fades down the sides. Glass pills behind running and focused apps, with an indicator in your accent colour. Glass-pill tabs, slim sliders, bead switches. Notifications and applet popups get a quiet header that never cuts across the glass. Accents follow the accent colour you pick in System Settings. KWin darkens and saturates the backdrop under the glass just enough to keep text legible, the way Liquify's material does. |
| **Window decoration** | An Aurorae theme drawn by KWin's native Aurorae renderer. Borderless: no frame around the window, just a compact titlebar that flows straight into the app's toolbar. A one-pixel glass edge and a two-layer shadow (wide and soft, plus a tight contact shadow) set each window apart, deeper on the active one. You can still resize from just outside the edge. The buttons are glass beads that light up on the active window and show their symbol on hover. |
| **Colour scheme** | Liquify's deep navy with its periwinkle accent, for every Qt and KDE app (or your own accent colour, if you've picked one). |
| **Animations** | Six KWin effects (see below). |
| **Extras** | An animated login splash, a translucent Konsole colour scheme (pick *Liquify* under Konsole → Edit Current Profile → Appearance), and a wallpaper in 16:9, 21:9 (ultrawide) and portrait sizes. |

![Launcher](docs/screenshots/launcher.png)

### The animations

| Effect | Motion |
| --- | --- |
| **Liquify Windows** | A window rises into place with a soft overshoot, a little taller than wide, then settles with a fading jelly wobble. Closing draws in a breath, then shrinks away and sinks. A window that fills the screen (a browser opening maximized) grows in without overshooting. |
| **Liquify Minimize** | The window pours into its task manager icon, stretching as it goes, and springs back out of it when restored, landing with a little give. Maximized windows glide back without overshoot. Click a task again mid-flight and the animation turns round from where it is. |
| **Liquify Popups** | Menus unfold from the side they were opened from (upwards from a bottom panel) with a small spring. Tooltips bloom in, and everything closes with a quick fade. |
| **Liquify Maximize** | Maximizing morphs the window to its new size in one smooth, quickly settling motion, cross-fading old contents into new. |
| **Liquify Focus** | The window you switch to catches the light and gives softly, like tapping glass. It stays quiet for windows that are opening, coming back from minimized, or maximized. |
| **Liquify Lift** | Grab a window and it lifts off the desktop, staying fully solid. Let go and it drops back and rings like jelly. It works alongside Wobbly Windows. |

Each effect has its own settings (**Speed**, and a **Jelly**, **Lift** or **Amount** strength) in *System Settings → Window Management → Desktop Effects*.

![Splash](docs/screenshots/splash.png)

## Built to stay smooth

- **Nothing runs at idle.** The effects use KWin's own animation engine: the script only starts an animation when something happens, and the compositor draws it on the GPU. Liquify adds no processes and no Kvantum.
- **Nothing is ever left half-animated.** Every animation layer ends exactly at rest, and a new animation cancels the old one first. A test that opened, minimised, restored, minimised-restored-minimised in quick succession and closed a window left it pixel-identical to the start.
- **Light on the GPU.** Minimize, restore and maximize move the window with transforms only: there's no forced re-blur of a large window every frame.
- **Dragging stays solid.** A browser tab torn off into its own window, or any window being dragged, is never faded or offset.
- **Games are left alone.** Fullscreen windows are never animated.
- **Nothing spills onto the next monitor.** Windows that fill their screen never spring past their size, so on a multi-monitor desk a maximized window doesn't flash onto the screen beside it.
- **No delayed animations.** In KWin 6.8 an animation queued with a delay distorts everything else running on the same window (a restore used to crawl out of its icon, then lurch to full size). Every Liquify motion starts at once and carries its spring in its own curve.
- **The global setting still applies.** Setting *Animation speed* to *Instant* turns the effects off. Otherwise they keep their own timing (with a Speed setting each) so the springs keep their shape.
- **Crisp at any scale.** Every slice of the Plasma Style sits on a 4 px grid, so at 125 % and 150 % scaling the panel and popups have no seams.

## Try it first

```sh
./try.sh
```

This opens a complete Plasma session with Liquify, its effects and the wallpaper, **inside a window**. It uses its own throwaway settings: your desktop isn't touched, and closing the window discards everything.

## Install

```sh
git clone https://github.com/Abbas-AG/liquify-kde
cd liquify-kde
./install.sh --apply
```

| Command | Does |
| --- | --- |
| `./install.sh` | Installs the theme into `~/.local/share` (no root). Nothing changes until you pick it in System Settings. |
| `./install.sh --apply` | Installs it and switches your desktop to Liquify: colours, Plasma Style, window decoration (with the window border size set to *None*), splash, frosted menus and the six effects. Run it again after updating and it reloads everything in place. If you use Wobbly Windows, it also tunes them to keep up with the pointer (stiffer springs, no wobble while resizing). |
| `./install.sh --revert` | Puts back exactly what `--apply` changed, setting by setting. Your other settings are left alone. |
| `./install.sh --uninstall` | Reverts, then removes the theme files. |

KWin only discovers new effects at login, so after the first `--apply` **log out and back in once** to start the animations. Your current ones keep running until then; everything else switches over immediately. Apps that were already open pick up the frosted menus the next time you open them.

## Requirements

- KDE Plasma 6 (developed and tested on Plasma 6.8 on Wayland), with KWin's Blur effect available.
- X11 should work, but hasn't been tested.
- The Plasma Style takes its colours from your colour scheme, so it follows your accent colour. It's made for dark schemes: `--apply` sets Liquify's.

## Building from source

The Plasma Style SVGs, the colour schemes and the window decoration are generated from one set of design tokens (`tools/tokens.py`, taken from Liquify's `ui/theme.slint`):

```sh
python3 tools/build.py                 # regenerate src/
python3 tools/preview/run.py out.png   # render the Plasma Style through KSvg, offscreen
python3 tools/wallpaper.py out.jpg 3840x2160
```

The KWin effects (`src/kwin/effects`), the global theme and the splash are written by hand.

## Licence

GPL-3.0-or-later. The wallpaper is CC BY-SA 4.0.
