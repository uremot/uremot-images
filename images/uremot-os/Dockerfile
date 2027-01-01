# The published image to build on. build.sh uses the local one instead.
ARG BASE_IMAGE=registry.uremot.com/uremot/desktop-base:1.49.0
FROM $BASE_IMAGE

# UremotOS: a tiling desktop with no compositor or animations, on one flat
# colour, built to be streamed and screenshotted.
RUN set -eux; \
    apt-get update; \
    apt-get install -y --no-install-recommends \
        # Window manager, bar, launcher, notifications, terminal
        adwaita-icon-theme \
        alacritty \
        dunst \
        i3-wm \
        libnotify-bin \
        polybar \
        rofi \
        x11-xserver-utils \
        xdg-utils \
        # The background colour, and the workspace namer's connection to i3
        hsetroot \
        python3-i3ipc \
        # Files, without its recommends, which bring thunar-volman's Removable Drives and Media
        thunar \
        # An editor and shell completion
        bash-completion \
        neovim \
        # Print and Shift+Print copy a screenshot to the clipboard
        maim; \
    rm -rf /var/lib/apt/lists/*

# The bar's icons and the Uremot mark
RUN --mount=type=bind,source=images/uremot-os/build,target=/build /build/desktop-assets.sh /build/mark-font.py

COPY --chown=root:root images/uremot-os/rootfs/ /
# Our shell settings come after Debian's. Its ~/.bashrc would set its own prompt over them, so the home folder has an
# empty one: installers such as nvm's add their line only to a file that is there.
RUN set -eux; \
    echo '. /etc/uremot/bashrc' >> /etc/bash.bashrc; \
    : > /home/uremot/.bashrc

# The author of commits until somebody sets another
RUN set -eux; \
    git config --system user.name "Uremot Bot"; \
    git config --system user.email bot@noreply.uremot.com

# LESS=-FRX keeps pager output on screen
ENV LC_ALL=C.UTF-8 \
    EDITOR=nvim \
    VISUAL=nvim \
    LESS=-FRX

LABEL org.opencontainers.image.title="UremotOS" \
      org.opencontainers.image.description="A tiling desktop made for a stream and for screenshots, for a person and an AI agent." \
      org.opencontainers.image.documentation="https://github.com/uremot/uremot-images/tree/main/images/uremot-os"

RUN /usr/local/lib/uremot/list-packages

# Fails the build if the desk user could change what root runs when the desk starts
RUN /usr/local/lib/uremot/check-boot-paths
