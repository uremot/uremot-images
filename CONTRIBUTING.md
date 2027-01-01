# Contributing

Thank you for helping. A pull request is welcome. For a new image or a larger change, open an issue first.

## Try a change

```bash
scripts/build.sh --app xfce                  # build one image and what it builds on
scripts/check.sh --app xfce --out desks      # start a desk of it, check it, and keep a screenshot and the logs
python3 -m unittest discover -s tests        # the scripts inside the images, in about ten seconds
```

Look at the screenshot too: the check can't tell a clean first screen from a cluttered one. It doesn't test the stream,
which needs Uremot. To use your image for real, [publish it](docs/make-your-own-app.md) for your own organization.

A pull request runs all three on x86-64 and arm64, and keeps the screenshots.

## Where a change goes

- **A file in an image** is in that image's `rootfs/`, at the path it has in the image. A file that several images use
  is in `shared/`.
- **Settings** go to a system folder such as `/etc/xdg`, never to the home folder. It belongs to whoever uses the desk,
  and no update changes it.
- **A file that is only needed while building** is in the image's `build/` folder.
- **What agents should know** about an image is in its `UREMOT.md`. Change it with the image.
- **How a desk looks** follows [docs/design.md](docs/design.md).
- **What root runs** follows [docs/security.md](docs/security.md). Every image ends with `check-boot-paths`, which fails
  the build when the desk user could change it.

A comment says why something is there, when the line itself doesn't.

## Releases

All images share one version.

1. `scripts/set-version.sh X.Y.Z` writes the version into the Dockerfiles, the example and the README. Merge that change.
2. A maintainer tags the merged commit `vX.Y.Z`.
3. The release workflow checks every image, waits for a maintainer's approval, and publishes them for x86-64 and arm64.
   The list of each image's Debian packages goes on the release's page.

If the run stops half way, use **Re-run failed jobs**. When it ends with a missing package list, the release's page stays
a draft. Copy the list from `/usr/share/uremot/packages.txt` on a desk of that version, attach it to the draft under the
name in the message, and re-run the job. `base` and `desktop-base` have no desk: for those, release a new version.

By contributing you agree that your work is under the [Apache License](LICENSE).
