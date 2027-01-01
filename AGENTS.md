# AGENTS.md

These are the container images of the desktops that [Uremot](https://uremot.com) runs for AI agents. This file is for an
agent that changes them. To use a desk, read the `UREMOT.md` of its image instead.

## Where things are

- `images/<name>/`: one image. `Dockerfile`; `rootfs/`, its files at the paths they have in the image; `build/`, files
  needed only while building; `catalog.json`, its name and description; `UREMOT.md`, what an agent on the desk should
  know. An image with a `UREMOT.md` is an App. `base` and `desktop-base` are what Apps build on.
- `shared/`: files of several images. `examples/`: a project with its own desk. `docs/`: the guides.
- `scripts/`: `build.sh`, `check.sh`, `set-version.sh`, `release.sh`. Each header says how to use it.

Which image builds on which is only in the `ARG BASE_IMAGE=` line of each Dockerfile.

## Check your change

```bash
python3 -m unittest discover -s tests
scripts/build.sh --app <name>
scripts/check.sh --app <name> --out desks
```

Then look at `desks/<name>.png`. Set `REGISTRY=<word>` for both scripts to keep your build apart from another one.

## Rules

- What root runs belongs to root. Copy with `--chown=root:root`, and keep `check-boot-paths` as the last step of every
  Dockerfile.
- Settings go to `/etc` or `/usr/share`, never to the home folder. It belongs to whoever uses the desk: no update
  changes it, and our start scripts leave it alone (`uremot-os-session` has the one exception). Two images have a
  `home/` all the same: KDE writes its look there itself at the first start, and Chromium reads its file for a new
  profile only.
- A program in `rootfs/` is executable in git, a settings file isn't. A test checks it.
- Keep the look in `docs/design.md`: one flat colour, no animation, nothing on the screen that nobody opened.
- Pin what isn't from Debian by version and checksum.
- Put no key, internal address or name of a customer in this repository. It is public.
- Write short, plain sentences. A comment says why, not what.
- When a desk behaves differently, change its `UREMOT.md`, its `README.md` and the guide that mentions it too.
- Never publish. A release needs a maintainer: `CONTRIBUTING.md`, "Releases".

## What isn't here

`uremot` and `uremot-webrtc`, the programs that run the agent and stream the screen, are closed source and come from the
machine a desk runs on. The website's docs are at https://uremot.com/docs, for agents also as Markdown:
https://uremot.com/llms.txt.
