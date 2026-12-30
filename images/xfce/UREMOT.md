# XFCE

A full XFCE desktop in the Uremot look: dark (Adwaita-dark), Geist for the interface, JetBrains Mono in the terminal,
Papirus icons, one flat colour behind the windows, and one panel at the top. The panel is the way in: Apps (the menu), a
terminal, Files (Thunar) and a browser (Firefox) button, the open windows, and the clock; a window's own title bar
closes it. XFCE's keys are bound as it ships them, but the browser or OS a person streams the desk from takes most of
them first (`Alt + F4` closes the person's own window), so this desk names none.

The desk includes `uremot`, `tmux`, git, curl, jq, ripgrep (`rg`), fd, tree, zip, unzip, less, htop,
xclip and the `gh` and `glab` shims. A new hire downloads and caches its selected harness on demand.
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
