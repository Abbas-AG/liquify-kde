<p align="center">
  <img src="docs/banner.svg" width="100%" alt="Liquify: liquid glass and jelly windows for KDE Plasma 6">
</p>

<h3 align="center">Your desktop is too serious. Let's fix that.</h3>

<p align="center">
  A KDE Plasma 6 theme where the panels are glass, the windows are jelly,<br>
  and closing an app is somehow the best part of your day.
</p>

<p align="center">
  <a href="#-have-a-poke"><b>Try it</b></a> &nbsp;·&nbsp;
  <a href="#-keep-it"><b>Install</b></a> &nbsp;·&nbsp;
  <a href="#-what-wobbles"><b>What wobbles</b></a> &nbsp;·&nbsp;
  <a href="#-whats-made-of-glass"><b>What's glass</b></a> &nbsp;·&nbsp;
  <a href="#-silly-but-well-behaved"><b>Is it safe?</b></a>
</p>

<picture>
  <source media="(prefers-reduced-motion: reduce)" srcset="docs/screenshots/desktop.png">
  <img src="docs/demo.webp" width="100%" alt="Windows popping open, wobbling as they're dragged, pouring into the taskbar and springing back out">
</picture>

<p align="center"><sub>No tricks, no speed-up. This is how it actually moves.</sub></p>

## 🫧 Have a poke

Not ready to commit? Try it **inside a window** first:

```sh
git clone https://github.com/Abbas-AG/liquify-kde
cd liquify-kde
./try.sh
```

You get a whole little Plasma desktop to fling around. Close the window and it never happened. Your real desktop doesn't feel a thing.

## 🍮 Keep it

Hooked? Good. From the same folder:

```sh
./install.sh --apply
```

Then **log out and back in once**, because KWin only spots new animations when you log in. No root needed.

Changed your mind? No hard feelings:

| Command | What it does |
| --- | --- |
| `./install.sh --revert` | Puts back exactly what it changed, and nothing else. |
| `./install.sh --uninstall` | Does that, then removes the theme files too. |

Picky? Run `./install.sh` on its own. It just copies the theme in, so you can choose the bits you like in System Settings.

## 🪼 What wobbles

| When you... | ...this happens |
| --- | --- |
| 🍞 **Open a window** | It pops up like toast, a bit too tall, then jiggles into shape. |
| 👋 **Close one** | It takes one little breath, then sinks away. |
| 🫗 **Minimise it** | It pours itself into its taskbar icon. Click again mid-pour and it turns right around. |
| 🐸 **Bring it back** | It leaps out of the icon and lands with a bit of give. |
| 🎈 **Pick it up** | It lifts off the desktop. Let go and it drops and rings like jelly. |
| 🪟 **Maximise it** | It stretches to fill the screen in one smooth go. |
| ✨ **Switch to it** | It catches the light, like you tapped the glass. |
| 🌱 **Open a menu** | It unfolds from wherever you clicked. Tooltips bloom. |

**Want more jelly? Less jelly?** Every effect has its own sliders in *System Settings → Window Management → Desktop Effects*.

> [!TIP]
> The stretchy dragging in the clip is Plasma's own **Wobbly Windows**. Liquify already tuned it to keep up with your hand, so just switch it on in Desktop Effects.

## 🧊 What's made of glass

![The app launcher in clear, blurred glass](docs/screenshots/launcher.png)

- **The panel** floats, and the apps you have open get little glass pills.
- **Menus, popups and tooltips** let your wallpaper glow through, blurred and vivid, with light catching the top edge.
- **Windows** lose their borders. The buttons are glass beads that light up when it's their turn.
- **Colours** are deep navy with a periwinkle glow, or whatever accent colour you've picked.

It also comes with a login splash with bouncing beads, a see-through Konsole theme, and a wallpaper that fits normal, ultrawide and portrait screens.

## 😇 Silly, but well behaved

- **It naps when you're not looking.** Nothing runs in the background. Animations only start when you do something, and your graphics card does the work.
- **It leaves your games alone.** Fullscreen windows are never touched.
- **It stays on its own monitor.** Maximised windows don't wobble onto the screen next door.
- **It doesn't leave a mess.** Every animation ends exactly where it should, even if you click like a maniac.
- **It knows when to stop.** Set *Animation speed* to *Instant* and all the fun is cancelled. (Monster.)

## 🤓 The fine print

- Made for **KDE Plasma 6**, and tested on Plasma 6.8 on Wayland. X11 should work, but nobody has checked.
- Best with a dark colour scheme. `--apply` sets one for you.
- For the see-through Konsole, pick *Liquify* under *Edit Current Profile → Appearance*.

<details>
<summary><b>Want to tinker?</b></summary>

<br>

Almost everything you see is generated from one file of colours and sizes, [`tools/tokens.py`](tools/tokens.py). Change it, rebuild, and see what happens:

```sh
python3 tools/build.py                          # rebuild the theme into src/
python3 tools/preview/run.py out.png            # preview the glass without installing it
python3 tools/wallpaper.py out.jpg 3840x2160    # make a wallpaper in any size
python3 tools/banner.py                         # remake the bouncy banner up top
```

The animations live in [`src/kwin/effects`](src/kwin/effects), one small script each.

A hard-won tip if you write your own: **don't use delayed animations.** In KWin 6.8, one animation with a delay distorts everything else moving on that window. Restoring a window used to crawl out of its icon, then lurch. So every Liquify motion starts at once and carries its bounce in its own curve.

</details>

## 🎧 Where it came from

[**Liquify**](https://github.com/Abbas-AG/liquify) started as a music player. Then the glass got out.

<p align="center">
  <br>
  Made by <a href="https://github.com/Abbas-AG">Abbas-AG</a> · <a href="LICENSE">GPL-3.0-or-later</a> · wallpaper CC BY-SA 4.0<br>
  <sub>No windows were harmed. Several were jiggled.</sub>
</p>
