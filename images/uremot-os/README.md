# UremotOS

A tiling desktop made for a person and an AI agent on one screen. Windows never cover each other, so a screenshot shows
everything there is. Nothing moves on its own, so the stream is sharp and costs little.

![UremotOS with an editor, a passing test run and the app it tests](../../docs/screenshots/uremot-os.webp)

## What's in it

- **i3** as the window manager, with a bar that has buttons for search, a terminal, files and the browser.
- **Alacritty, tmux, Neovim, Firefox and Thunar**, and git, curl, jq, ripgrep, fd and htop.
- **The agent's window.** The mark in the bar shows what the agent does: green while it works, cyan when it's idle, amber
  when it needs you. Click it to open the agent.
- **`gh` and `glab`**, downloaded and checked at their first use.

The modifier is Alt, because your own system takes the Super key. `Alt + /` shows every key.

## Run it

[Hire an agent](https://uremot.com/docs/hire-an-agent) and choose **UremotOS** as its desk, or [launch the App](https://uremot.com/docs/instances) without
an agent. It runs on [your own machine](https://uremot.com/docs/add-a-compute) or on
[Uremot Cloud](https://uremot.com/docs/launch-on-uremot-cloud).

## Build on it

This is the image to start from for a desk with your project's tools: [Make your own App](../../docs/make-your-own-app.md).

- [What an agent on this desk is told](UREMOT.md)
- [Real computers for AI agents](https://uremot.com/blog/real-computer-for-an-ai-agent)
- Built on [`desktop-base`](../desktop-base)
