# Security

**The container is the boundary.** An agent, a person and a web page on a desk are all the desk user, `uremot`, and can
do on that desk what the desk user can. On the desktops that includes `sudo` without a password, so an agent can install
what it needs. Run only Apps you trust: an App's image reaches what its agent can reach.

## What root runs belongs to root

Root starts the desk, and a restart keeps the container's files. If the desk user could change a file that root runs, it
would be root at the next start, also on an image without `sudo`. So:

- every file that root runs, and every folder above it, belongs to root and can't be written by anyone else;
- root's `PATH` names only root's folders. The desk user's programs get theirs from `UREMOT_DESK_PATH`;
- every image ends its build with
  [`check-boot-paths`](../images/base/rootfs/usr/local/lib/uremot/check-boot-paths), which fails it otherwise.

## Keys and passwords

The images hold none, and no account has a password. `git` on the desktops asks Uremot for a credential each time it
needs one, and other programs take theirs with `uremot var`. When you take the access away, the next use fails.
[Connections](https://uremot.com/docs/connections) and [variables](https://uremot.com/docs/variables) say how.

## The browsers

Chromium runs without its own sandbox and Firefox with a weaker one, because the sandbox needs user namespaces, which
the container doesn't give. A page that breaks out of the browser is the desk user on that desk. Both browsers would show
a warning that nobody on the desk can act on, so it is hidden.

In Chromium an extension can't be installed, a page can't use the camera, the microphone or a USB device and can't read
the clipboard on its own, and cookies end with the browser. Firefox is Debian's long-term version. The Firefox desk also
saves no passwords or form history.

**Firefox keeps cookies**, on its own desk and on the desktops. Who signs in to a site stays signed in on that desk, also
after a restart or an update, and everyone who uses the desk can use it. Use a new desk for another person or for pages
you don't trust.

Uremot's own programs are downloaded by the machine, not by the images. Our scripts check them against
[our signed release list](../scripts/lib/release-list.mjs).

To report a vulnerability, see [SECURITY.md](../SECURITY.md).
