# What every full desktop shares. UremotOS, XFCE and KDE build on this, so each of their Dockerfiles holds only its own
# desktop. Chromium and Firefox show one browser and nothing else, and build on the base.
#
# The published image to build on. build.sh uses the local one instead.
ARG BASE_IMAGE=registry.uremot.com/uremot/base:1.48.0
FROM $BASE_IMAGE

RUN set -eux; \
    apt-get update; \
    apt-get install -y --no-install-recommends \
        # The browser, and the app icons with what GTK draws them with
        firefox-esr \
        librsvg2-common \
        papirus-icon-theme \
        # The command line. The base has curl, xclip and zip. There is no ssh client: git reaches every host over
        # https, through the platform's credential helper (gitconfig).
        fd-find \
        git \
        htop \
        jq \
        less \
        ripgrep \
        sudo \
        tree \
        unzip \
        # Fonts: JetBrains Mono for terminals, FreeMono for the symbols it lacks. build/fonts.sh adds Geist.
        fonts-freefont-ttf \
        fonts-jetbrains-mono; \
    ln -s /usr/bin/fdfind /usr/local/bin/fd; \
    rm -rf /var/lib/apt/lists/*

# A lock screen asks for the password. sudo doesn't.
RUN set -eux; \
    usermod --append --groups sudo uremot; \
    echo 'uremot:uremot' | chpasswd; \
    echo '%sudo ALL=(ALL:ALL) NOPASSWD: ALL' > /etc/sudoers.d/uremot; \
    chmod 440 /etc/sudoers.d/uremot; \
    visudo --check

# gh and glab are one script. It uses an installed tool, else it fetches one through `uremot tool`.
COPY --chown=root:root images/desktop-base/rootfs/ shared/firefox/ /

# The fonts, and a check that each generic family resolves to the one we chose
RUN --mount=type=bind,source=images/desktop-base/build,target=/build /build/fonts.sh

# With no locale a terminal program takes the desk for ASCII. C.UTF-8 needs no locales package.
ENV LANG=C.UTF-8

LABEL org.opencontainers.image.title="Uremot desktop base" \
      org.opencontainers.image.description="What UremotOS, XFCE and KDE share: Firefox, command line tools, fonts and git." \
      org.opencontainers.image.documentation="https://github.com/uremot/uremot-images/tree/main/images/desktop-base"

RUN /usr/local/lib/uremot/list-packages

# Fails the build if the desk user could change what root runs when the desk starts
RUN /usr/local/lib/uremot/check-boot-paths
