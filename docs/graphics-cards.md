# Graphics cards

One image works with an NVIDIA, Intel or AMD graphics card, and with none. The card is used for two separate things, and
each works or fails without the other:

```
Video:     X (dummy driver) -> capture -> GStreamer -> encoder on the card or in software -> WebRTC
Programs:  program -> vglrun (VirtualGL) -> the card through EGL -> back to the X display
```

X itself never uses the card: it runs the `dummy` driver.

|  | No card | Intel or AMD | NVIDIA |
| --- | --- | --- | --- |
| Video encoder | `openh264enc` | `vah264lpenc`, `vah264enc` | `nvautogpuh264enc` |
| Programs draw with | llvmpipe | VirtualGL and Mesa | VirtualGL and NVIDIA's EGL |
| The container needs | nothing | `/dev/dri` | the `nvidia` runtime and its variables |

GStreamer offers an encoder only when it finds the hardware for it, so the desk picks at its start: NVIDIA first, then
Intel or AMD, then software. To see which one it took:

```bash
docker exec <container> grep "encoder enabled" /var/log/uremot/uremot.log
```

## What Uremot gives a desk

A [machine you add to Uremot](https://uremot.com/docs/add-a-compute) gives its desks every card it finds. `uremot compute run --container-gpu none` stops that, and
`intel` or `nvidia` gives only that one. For NVIDIA the machine needs the
[container toolkit](https://docs.nvidia.com/datacenter/cloud-native/container-toolkit/latest/install-guide.html), and
Docker must know its runtime:

```bash
sudo nvidia-ctk runtime configure --runtime=docker && sudo systemctl restart docker
```

The images don't set `NVIDIA_VISIBLE_DEVICES` or `NVIDIA_DRIVER_CAPABILITIES`. An image that does takes the card on any
machine where NVIDIA's runtime is the default, even when its owner said no.

## In the desk

[`entrypoint.sh`](../images/base/rootfs/usr/bin/entrypoint.sh) does two things for the card:

- At the start it adds the desk user to the group of every `/dev/dri` render node and of `/dev/kvm`. The host's group id
  usually names no group in the container, so it makes one. When the id names a group that has nothing to do with
  devices, the device moves to a group of its own instead. This must happen before the video program starts.
- As a wrapper, `entrypoint.sh <program>`, it runs the program under `vglrun` when there is a card, and directly when
  there is none. One supervisord file then works on both.

VirtualGL is never on for the whole desk. It would also catch the video encoder's calls and make it slow, and it breaks
programs with a GPU process of their own, such as Electron ones. In a terminal, run `vglrun <program>`.

## Check it

```bash
ls /dev/dri                     # on the host: renderD128 or more, not only card0
vainfo                          # in the desk, Intel and AMD: VAProfileH264High : VAEntrypointEncSlice
glxinfo -B                      # in the desk: llvmpipe
vglrun glxinfo -B               # in the desk: your card
```
