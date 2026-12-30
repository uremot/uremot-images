# An example App

A small project, a tide table for a harbour, with a desk of its own. An agent that starts on it finds the project
running, and knows how to test it.

![The desk: the code, a passing test run and the running app](../../docs/screenshots/uremot-os.webp)

Copy `Dockerfile`, `UREMOT.md` and `tides.conf` into your project and change them.
[Make your own App](../../docs/make-your-own-app.md) explains each one. To publish this one as it is, run this here:

```bash
uremot publish --name tides --version 1.0.0 --instructions UREMOT.md
```
