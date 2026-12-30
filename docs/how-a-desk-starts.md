# How a desk starts

A desk is one container. Its first process is [`entrypoint.sh`](../images/base/rootfs/usr/bin/entrypoint.sh), as root.

1. **The entrypoint prepares the desk.** It lets the desk user, `uremot`, use the graphics card and `/dev/kvm` when the
   machine lent them, and removes what a killed desk left behind, such as the X display's lock.
2. **The desk takes Uremot's programs from its machine**, which offers them at `/opt/uremot`: `uremot`, which runs the
   agent, and `uremot-webrtc`, which streams the screen. A first start waits two minutes for them, and without them the
   desk ends. Later starts take a newer version when there is one, and go on without it when that fails.
3. **The entrypoint becomes supervisord**, which starts everything else and starts it again when it ends:

| Program | What it does |
| --- | --- |
| `dbus`, `x-server`, `pulseaudio` | The message bus, the screen (`:99`) and the sound |
| `uremot-os`, `xfce`, `kde`, `chromium` or `firefox` | The desktop or the browser |
| `uremot` | Streams the screen and the sound, and takes your mouse and keyboard |
| `uremot-agent` | Runs the desk's agent, if it has one |
| `uremot-updater` | Moves the desk to a newer version of Uremot's programs while it runs |

Everything but the updater and the message bus runs as the desk user.

## Look into a desk

```bash
sudo supervisorctl -c /etc/uremot/supervisord.conf status     # what runs
ls /var/log/uremot                                            # one log per program
sudo supervisorctl -c /etc/uremot/supervisord.conf restart xfce
```

The browsers have no terminal and no `sudo`. Look into those from the machine, with `docker exec`.

## The screen

X runs with its `dummy` driver, so there is no monitor. A desk starts at 1280x1024, and the stream changes the size to
fit the window you watch it in. [`xorg.conf`](../images/base/rootfs/etc/uremot/xorg.conf) has the sizes it can take.

## Where to read on

- [Graphics cards](graphics-cards.md): how the stream picks an encoder.
- [Security](security.md): what root runs, and why the desk user can't change it.
- [How Uremot works](https://uremot.com/docs/how-uremot-works): the machines, desks and services around it.
- [How an agent sees its screen](https://uremot.com/blog/how-an-agent-sees-its-screen).
