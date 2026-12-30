# KDE Plasma

A KDE Plasma desktop in the Uremot look, kept light: Breeze Dark, Geist for the interface, JetBrains Mono in Konsole,
Papirus icons, one flat colour behind the windows, one panel at the top, and no compositing, animations, splash, screen
lock, file indexing (Baloo) or update notifier. The panel is the way in: the launcher (where typing searches), Konsole,
Files (Dolphin) and Firefox, the open windows, the tray and the clock; a window's own title bar closes it. KDE's keys
are bound as it ships them, but the browser or OS a person streams the desk from takes most of them first, so this desk
names none.

The desk includes `uremot`, `tmux`, git, curl, jq, ripgrep (`rg`), fd, tree, zip, unzip, less, htop,
xclip, Kate, Ark and the `gh` and `glab` shims. A new hire downloads and caches its selected harness on demand.
The owner can open the agent’s Terminal in Chat. Use a derived image for a language toolchain.
`docker` and `systemctl` do not work here. `sudo` needs no password.

The clipboard is the desk's X clipboard: `xclip -selection clipboard -o` reads it and `xclip -selection clipboard`
writes it, and an agent's `read_clipboard` reads the same one.

A hired agent on this desk starts with the platform's MCP door, with the desk's own key, and Playwright MCP's browser
tools (`playwright`), a Chromium shown on this desktop, so the person watches what the agent does; it uses them for web
pages instead of screenshots. A harness you start by hand gets no Uremot door and no Uremot tools.

## Credentials

Nothing long-lived is in this Instance. A tool asks the platform at the moment of use, through `uremot var`, for what
the launch granted, and the platform answers only while the connection stands. `uremot var list` names each grant and
says how it is used; read it first.

- **Anything** takes `uremot var get NAME` into one process, nothing exported for the session:
  `SOME_TOKEN=$(uremot var get NAME) some-tool ...`, where `NAME` is the grant's name from `uremot var list`.
- **git** needs nothing from you. `/etc/gitconfig` points the credential helper at the platform for every host, so
  `git push`, `git clone` of a private repository and `git fetch` get a credential for that one repository as they
  run, on any host a grant covers. Use https URLs; there is no ssh key here.
- **gh and glab** need no connection to install: `token=$(uremot var get NAME) && GH_TOKEN=$token gh ...`, and for GitLab
  `token=$(uremot var get NAME) && GITLAB_HOST=HOST GITLAB_TOKEN=$token glab ...`, HOST being the one
  in the connection's instructions. The shims call `uremot tool gh|glab`, which fetches, verifies and
  caches the vendor CLI on first use.
