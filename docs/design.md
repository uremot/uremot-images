# Why the desktops look like this

A desk's screen has two readers: a person sees it as video, and a model as a screenshot. That decides how it looks.

- **One flat colour behind the windows, `#0b1417`, and no picture.** An idle desk then costs the video almost nothing.
- **No animations and no compositor.** Movement costs bandwidth, and a screenshot may catch it halfway.
- **Different things differ in brightness, not only in colour.** Video keeps brightness better than colour.
- **Text is smoothed in grey, not with coloured edges**, which the video would smear.
- **Nothing is on the screen that you didn't open**: no tour, tip, update notice or lock screen.
- **The desk names few keys.** Your own browser and system take most shortcuts before the desk sees them, so everything
  can be done with the mouse. UremotOS uses Alt, because the system takes the Super key.

## The same on every desktop

UremotOS, XFCE and KDE share their fonts, icons and terminal colours:

| What | Which |
| --- | --- |
| Interface | [Geist](https://vercel.com/font) |
| Terminal | JetBrains Mono, with FreeMono for the symbols it lacks |
| Icons | Papirus |
| Terminal colours | [UremotOS's](../images/uremot-os/rootfs/etc/xdg/alacritty/alacritty.toml). A test fails when another desktop's differ |

Fonts are chosen in
[`59-uremot-fonts.conf`](../images/desktop-base/rootfs/etc/fonts/conf.d/59-uremot-fonts.conf). fontconfig reads its files
in order, and Debian's own choice is in `60-latin.conf`, so the number has to be lower.
