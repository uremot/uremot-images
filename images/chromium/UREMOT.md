# Chromium

One Chromium window on its own desk, nothing else: no panel, no terminal and no file manager. openbox keeps the window
maximized at the stream's size. It opens on a blank page, with no account and no sync. Cookies end with the browser, so
a sign-in is gone when it closes. It is in dark mode with GPU rasterization where the host lends a GPU. Its toolbar is
the way around: a person's own browser or OS takes most keyboard shortcuts first, `Ctrl + T`, `Ctrl + W` and `Alt + F4`
among them, so this desk names no keys.

Downloads go to `~/Downloads`. File pickers and developer tools work. A page can't use the camera or the microphone, and
can't read the clipboard on its own; pasting works.

No browser extension is installed, and policy blocks installing one. Search is DuckDuckGo, which Debian's Chromium
build sets as its default.

The desk includes `uremot`, `tmux` and `xclip`. A new hire downloads and caches its selected harness on demand.
The owner can open the agent’s Terminal in Chat. For a desktop shell or package installation, use UremotOS.
Chromium's own sandbox is off (`--no-sandbox`): the container is the boundary.

The clipboard is the desk's X clipboard; an agent's `read_clipboard` reads it.

A hired agent on this desk starts with the platform's MCP door, with the desk's own key, and Playwright MCP's browser
tools (`playwright`), a separate Chromium the agent drives, shown on this desk. A harness you start by hand gets no
Uremot door and no Uremot tools.

## Credentials

Nothing long-lived is in this Instance: Chromium saves no passwords and keeps no sign-in. A sign-in a page needs is the
person's, typed in the stream, and is gone when the window closes. A browser that is killed can leave what a site stored.
