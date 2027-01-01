# Make your own App

An [App](https://uremot.com/docs/apps) is an image that Uremot can start as a desk. With your own, every agent starts on
a desk that already has your project's tools, and knows how to build and test it.

Your AI can do all of this: in your project, ask it to put the project on Uremot. The
[uremot-onboard](https://uremot.com/skills/uremot-onboard/SKILL.md) skill writes the files, builds and publishes.
[Install our skills](https://uremot.com/docs/skills) first. By hand, it goes like this.

## Start from the example

[`examples/tides`](../examples/tides) is a small project with a desk of its own. Copy the first three files into yours:

| File | What it does |
| --- | --- |
| [`Dockerfile`](../examples/tides/Dockerfile) | Starts from UremotOS, installs what the project needs and copies the project in |
| [`UREMOT.md`](../examples/tides/UREMOT.md) | Tells an agent how to run, test and change the project |
| [`tides.conf`](../examples/tides/tides.conf) | Starts the project's server with the desk and keeps it running |
| `tides.py`, `index.html`, `test_tides.py` | The project: a tide table for a harbour |

![The example's desk: its code, a passing test run and the running app](screenshots/uremot-os.webp)

## Choose what to build on

| Build on | When |
| --- | --- |
| [`uremot-os`](../images/uremot-os) | Almost always. It has a terminal, an editor, files, Firefox and git |
| [`xfce`](../images/xfce) or [`kde`](../images/kde) | People will work on the desk too and want ordinary windows |
| [`android-development`](../images/android-development) | The project is an Android app |
| [`base`](../images/base) | The desk shows one program and nothing else, as [`chromium`](../images/chromium) does |

## Write the Dockerfile

- **Name a version** in `FROM`, not `latest`. The desk then changes only when you change it.
- **Leave the start alone.** Set no `CMD` or `ENTRYPOINT`: the base's prepares the desk before your programs run.
- **To start a program with the desk**, copy a [supervisord](https://supervisord.org/configuration.html) file into
  `/etc/uremot/supervisord/`, as the example does. Its output goes to `/var/log/uremot/`.
- **What root runs must be root's.** Copy such files with `--chown=root:root`, and end with
  `RUN /usr/local/lib/uremot/check-boot-paths`, which fails the build if the desk user could change one.
  [Security](security.md) says why.
- **Put programs in `/opt` or `/usr/local`, and settings in `/etc`**, where ours are. There a newer version of your App
  replaces them. What the image has in the home folder, `/home/uremot`, reaches a desk once, when it's made. From then
  on it belongs to whoever uses the desk, and no update changes it. The project's folder may go there, as in the
  example: in a git checkout, `git pull` renews it.
- **On [`xfce`](../images/xfce), the panel's and the terminal's settings** are `xfce4-panel.xml` and
  `xfce4-terminal.xml` in `/etc/xdg/xfce4/xfconf/xfce-perchannel-xml/`. Change those. XFCE no longer reads
  `panel/default.xml` and `terminal/terminalrc` in `~/.config/xfce4`.
- **Keep the desk user's folders out of `PATH`.** Put them in `UREMOT_DESK_PATH`, for example
  `ENV UREMOT_DESK_PATH=/home/uremot/.local/bin:$PATH` for what somebody installs there with `pipx` or `uv`. Everything
  the desk user runs gets that one.
- **`COPY --chmod=644` also gives 644 to a folder it creates**, and then only root can open it. Create the folder first,
  with `RUN install -d`.
- **Put no key, token or password in the image.** Give them to the desk when it starts, as
  [variables](https://uremot.com/docs/variables) or [connections](https://uremot.com/docs/connections).

## Tell agents about it

An agent reads `UREMOT.md` before it works on the desk. Say what the project is, where it is, how to run and test it, and
what to leave alone. Keep it short, 32 KB at most. The [example's](../examples/tides/UREMOT.md) is eleven lines.

## Publish it

With Docker and the [`uremot` program](https://uremot.com/docs/cli) installed, in the project's folder:

```bash
uremot publish --name tides --version 1.0.0 --instructions UREMOT.md
```

It builds the image, pushes it to your organization's private repository and makes it an App, which you find in the
Console under **Resources**, **Apps**, **Mine**. Then [hire an agent](https://uremot.com/docs/hire-an-agent) onto it.

- **A change** is a new `--version`. New desks start with the newest one.
- **For x86-64 and arm64**, publish the same version once from a machine of each kind.
- **What the App needs at launch**, name with `--variable DATABASE_URL`: the name only, never a value.

[Publish your own App](https://uremot.com/docs/publish-an-app) has every option, and how to publish from CI.

## Give it a database or another service

A desk has a screen. A [service](https://uremot.com/docs/services) has only an address: PostgreSQL, Valkey, NATS or any
public image. Run it as an Instance of its own beside the desk, not inside the image, so that several desks can use it
and it keeps its data when a desk goes.

```bash
uremot publish --name postgres --image postgres:18
```

Launch it on the same machine as the desk, and the desk reaches it by its network name, such as `postgres:5432`.

## Try the image before you publish

The registry needs a sign-in, so a plain `docker build` can't fetch the image that yours starts from. `uremot publish`
can. To build without it, build ours here first and name that one:

```bash
scripts/build.sh --app uremot-os
docker build --build-arg BASE_IMAGE=uremot/uremot-os:latest -t tides examples/tides
```

## Change one of ours

To change a desktop itself, copy or edit its folder in [`images/`](../images) and run `scripts/build.sh --app <name>`.
Then publish it under a name of your own. If you give it to others, read [TRADEMARKS.md](../TRADEMARKS.md) first.
