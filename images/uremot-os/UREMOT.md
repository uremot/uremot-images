# UremotOS

A tiling desktop (i3, Alt is the modifier, no compositor) with a terminal, Files (Thunar), Firefox, neovim, tmux,
the Uremot CLI, git, curl, jq, ripgrep, fd, tree, zip, unzip, less, htop and xclip, built to be streamed to
a person and screenshotted by a model. The bar holds the Uremot mark, Search, a terminal, a files and a browser button,
the workspaces with their apps' icons, the clock and help. `Alt + /` shows the keys. `Print` copies a screenshot to the
clipboard, `Shift + Print` a region you drag. On a desk with an agent, the mark shows the agent's state (green working,
cyan idle, amber when it needs you); clicking it or `Alt + g` opens and closes the agent's window, and right-click opens
its menu. Closing the window detaches, and the agent keeps working. The owner can also open the
agent’s Terminal in Chat. A new hire downloads and caches its selected harness on demand.
A derived image adds the project’s toolchains. The `gh` and `glab` shims prefer an existing CLI in an absolute
PATH directory, preserving a derived image's own installation. Otherwise, on first use the runtime fetches,
verifies and caches the vendor CLI, then runs it with
your arguments. A hired agent's harness gets the platform's MCP door, with the desk's own key, at each start of the
agent, and Playwright MCP's browser tools (`playwright`), a Chromium shown on this desktop so you watch what the agent
does; it uses them for web pages instead of screenshots. A harness you start by hand gets no Uremot door and no Uremot
tools.

## Change the desktop's settings

Ours are in `/etc`. Yours go in the home folder and win over them.

- **bash and rofi (Search)** read ours first, so yours need only what differs: `~/.bashrc` and
  `~/.config/rofi/config.rasi`.
- **i3, Alacritty, Neovim, tmux, polybar (the bar) and dunst (the notifications)** read only yours once there is one.
  If there is none, copy our folder and change the copy: `cp -rn /etc/xdg/i3 ~/.config/`. The others are `alacritty`,
  `nvim`, `tmux`, `polybar` and `dunst`. For Neovim, yours is an `init.vim` or an `init.lua`, never both.
- **To see a change**, open the program again. For i3, the bar and the notifications, press `Alt + Shift + r` or run
  `i3-msg restart`. Your windows stay open. In tmux, press `Ctrl + b`, then `r`.
- **A desk made with version 1.49 or older** may have copies of ours in its home folder, and those win. Delete a copy to
  get the current one.

## Credentials

The image holds no credential. A tool asks the platform at the moment of use, through `uremot var`,
for what the launch granted, and the platform answers only while the connection stands: revoked in the
Console, the next use fails with the reason on stderr. `uremot var list` names each grant and
says how it is used; read it first.

- **git** needs nothing from you. `/etc/gitconfig` points the credential helper at the platform for every
  host, so `git push`, `git clone` of a private repository and `git fetch` get a credential for that one
  repository as they run, on any host a grant covers. Use https URLs; there is no ssh key here.
- **Anything else** takes `uremot var get NAME` into one process, nothing exported for the session:
  `SOME_TOKEN=$(uremot var get NAME) some-tool ...`, where `NAME` is the grant's name from
  `uremot var list`.

The provider CLIs need no connection to install. To use a GitHub connection from the listing, run
`token=$(uremot var get NAME) && GH_TOKEN=$token gh ...`; for GitLab use `token=$(uremot var get NAME) && GITLAB_HOST=HOST GITLAB_TOKEN=$token glab ...`, HOST being the one
in the connection's instructions.
Their shims call `uremot tool gh|glab`; the same verified cache and `AGENT_TOOL_HOLDS` apply as for harnesses.
Toolkit provider commands reuse a verified receipt for six hours between successful vendor resolutions; holds are
checked on every invocation. A derived image's existing CLI is used directly, and copied shims are skipped too.

## Optional App variables

`GIT_AUTHOR_NAME` and `GIT_AUTHOR_EMAIL`, set at launch, are the author of every commit on the desk. What the launch
leaves out comes from `git config --global user.name` and `user.email`, or is `Uremot Bot <bot@noreply.uremot.com>`.
The committer is the same in a hired agent's own commands, and `UremotOS <instance+INSTANCE_PREFIX@noreply.uremot.com>`
in the desktop's terminals.
