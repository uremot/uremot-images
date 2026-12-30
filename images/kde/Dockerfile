# The published image to build on. build.sh uses the local one instead.
ARG BASE_IMAGE=registry.uremot.com/uremot/desktop-base:1.47.0
FROM $BASE_IMAGE

# The session is X11: trixie has no plasma-workspace-wayland.
RUN set -eux; \
    apt-get update; \
    apt-get install -y --no-install-recommends \
        ark \
        dolphin \
        kate \
        kde-plasma-desktop \
        konsole \
        kwin-x11 \
        systemsettings \
        vim; \
    rm -rf /var/lib/apt/lists/*

# The Uremot look: Breeze Dark with Geist and Papirus, one panel, one activity on a flat colour, and UremotOS's terminal in
# Konsole. The desk stays light: no splash, compositing, animations, file indexing, update notices or screen lock. KDE's
# keys stay as it ships them.
COPY --chown=root:root images/kde/rootfs/ /
COPY --chown=uremot:uremot images/kde/home/ /home/uremot/
# Closed to others, as the base made them. The copy opened them.
RUN chmod 700 /home/uremot/.local /home/uremot/.local/share
# kdeglobals holds Breeze Dark's colours, as plasma-apply-colorscheme would write them, and then our settings
RUN --mount=type=bind,source=images/kde/build,target=/build \
    { cat /usr/share/color-schemes/BreezeDark.colors; echo; cat /build/kdeglobals; } > /home/uremot/.config/kdeglobals; \
    chown uremot:uremot /home/uremot/.config/kdeglobals

LABEL org.opencontainers.image.title="KDE Plasma" \
      org.opencontainers.image.description="KDE Plasma in a container, for a person and an AI agent." \
      org.opencontainers.image.documentation="https://github.com/uremot/uremot-images/tree/main/images/kde"

RUN /usr/local/lib/uremot/list-packages

# Fails the build if the desk user could change what root runs when the desk starts
RUN /usr/local/lib/uremot/check-boot-paths
