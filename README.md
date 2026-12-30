# Uremot images

**Linux desktops for AI agents, in containers.** An agent gets a real screen, a keyboard and a mouse, and you watch it
work, live in your browser. [Uremot](https://uremot.com) runs these images on your own machine or in its cloud.

[Website](https://uremot.com) · [Docs](https://uremot.com/docs) · [Get started](https://uremot.com/docs/getting-started) ·
[Make your own](docs/make-your-own-app.md)

![Six desks: UremotOS in front, with KDE Plasma, XFCE, Firefox and Android Development behind it](docs/screenshots/desks.webp)

## The desktops

| [![UremotOS with an editor, a passing test run and the app it tests](docs/screenshots/uremot-os.webp)](images/uremot-os) | [![XFCE with a spreadsheet, a folder and a terminal](docs/screenshots/xfce.webp)](images/xfce) |
| --- | --- |
| **[UremotOS](images/uremot-os)**: made for agents. Windows never cover each other and nothing moves on its own. Start here. | **[XFCE](images/xfce)**: a light desktop with ordinary windows. LibreOffice here came with one `apt install`. |
| [![KDE Plasma with Kate, Dolphin, Konsole and Firefox](docs/screenshots/kde.webp)](images/kde) | [![Android Development with an app running in the simulator](docs/screenshots/android-development.webp)](images/android-development) |
| **[KDE Plasma](images/kde)**: the full desktop, with its editor and file manager. | **[Android Development](images/android-development)**: build an Android app and try it in a simulator. |
| [![Chromium on uremot.com](docs/screenshots/chromium.webp)](images/chromium) | [![Firefox with a map of Nice](docs/screenshots/firefox.webp)](images/firefox) |
| **[Chromium](images/chromium)**: one browser, nothing else. | **[Firefox](images/firefox)**: one browser, nothing else. |

These are screenshots of the images in this repository. The map is © OpenStreetMap contributors.

Every image runs on x86-64 and arm64, except Android Development, which is x86-64 only. Each works with an NVIDIA, Intel
or AMD graphics card, or [with none](docs/graphics-cards.md).

## Run one

1. [Set up Uremot](https://uremot.com/docs/getting-started), or let
   [your AI do it](https://uremot.com/docs/set-up-with-your-ai).
2. Choose where it runs: [your own computer or server](https://uremot.com/docs/add-a-compute), or
   [Uremot Cloud](https://uremot.com/docs/launch-on-uremot-cloud).
3. [Hire an agent](https://uremot.com/docs/hire-an-agent) onto one of these desktops, give it work, and
   [watch it](https://uremot.com/docs/watch-a-desk).

The images need Uremot. A plain `docker run` waits two minutes for the machine's Uremot programs and then ends.

## Make it yours

A desk with your project's tools in it is a few lines on top of one of these images:

```dockerfile
FROM registry.uremot.com/uremot/uremot-os:1.48.0
RUN apt-get update && apt-get install -y --no-install-recommends golang && rm -rf /var/lib/apt/lists/*
RUN /usr/local/lib/uremot/check-boot-paths
```

```bash
uremot publish --name my-app --version 1.0.0 --instructions UREMOT.md
```

[Make your own App](docs/make-your-own-app.md) goes through it with a [complete example](examples/tides), the one in the
first screenshot. It also shows how to give a desk a [database or another service](https://uremot.com/docs/services).

## How a desk works

```mermaid
flowchart LR
    subgraph desk [The desk, one container]
        apps[Programs] --> x[X display and sound]
        x --> stream[Video encoder]
        agent[The AI agent] --> apps
        agent -. screenshots .-> x
    end
    stream <-- WebRTC --> you[You, in a browser]
```

The images hold the desktop. The two Uremot programs, one that runs the agent and one that streams the screen, come from
the machine, so a desk gets their updates without a new image. [How a desk starts](docs/how-a-desk-starts.md) has the
details.

## Build them here

You need Docker with buildx. To check a desk you also need `curl`, `jq` and Node.js.

```bash
scripts/build.sh               # every image, as uremot/<name>:latest
scripts/build.sh --app xfce    # one, with the images it builds on
scripts/check.sh --app xfce    # start a desk of it, check it and take a screenshot
```

| Folder | What it holds |
| --- | --- |
| [`images/`](images) | One folder per image. `rootfs/` and `home/` hold its files at the paths they have in the image |
| [`shared/`](shared) | Settings that several images use: Firefox's, and the browser desks' window manager |
| [`examples/`](examples) | A project with its own desk, to copy |
| [`scripts/`](scripts) | Build, check and release |
| [`tests/`](tests) | Tests of the scripts inside the images, which need no Docker |
| [`docs/`](docs) | The guides below |

## Read more

| Here | On uremot.com |
| --- | --- |
| [Make your own App](docs/make-your-own-app.md) | [Apps and the Marketplace](https://uremot.com/docs/apps) |
| [How a desk starts](docs/how-a-desk-starts.md) | [Publish your own App](https://uremot.com/docs/publish-an-app) |
| [Why the desktops look like this](docs/design.md) | [Services](https://uremot.com/docs/services) |
| [Security](docs/security.md) | [How an agent sees its screen](https://uremot.com/blog/how-an-agent-sees-its-screen) |
| [Graphics cards](docs/graphics-cards.md) | [Hire agents from your own program](https://uremot.com/docs/sdk) |

Our other public repositories: [skills](https://github.com/uremot/skills), which connects Claude Code, Codex and Gemini
CLI to Uremot, and [uremot-sdk](https://github.com/uremot/uremot-sdk), for six languages.

## Licence

The files in this repository are under [Apache-2.0](LICENSE). It doesn't cover the Uremot name and logo:
[TRADEMARKS.md](TRADEMARKS.md) says how you may use them.

The images also hold Debian and other programs, each under its own licence. Every image lists its Debian packages in
`/usr/share/uremot/packages.txt`, and [our open source page](https://uremot.com/legal/open-source) says how to get their
sources.

To change something, see [CONTRIBUTING.md](CONTRIBUTING.md). Report a security problem as
[SECURITY.md](SECURITY.md) says, never in a public issue.
