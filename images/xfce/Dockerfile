# The published image to build on. build.sh uses the local one instead.
ARG BASE_IMAGE=registry.uremot.com/uremot/desktop-base:1.48.0
FROM $BASE_IMAGE

# gnome-themes-extra has a dark Adwaita for GTK 3.
RUN set -eux; \
    apt-get update; \
    apt-get install -y --no-install-recommends \
        gnome-themes-extra \
        vim \
        xfce4 \
        xfce4-terminal; \
    rm -rf /var/lib/apt/lists/*

# The Uremot look, which XFCE takes at its first start: one flat colour with no picture, dark settings, one panel, and
# UremotOS's terminal. helpers.rc names Firefox, or the panel's browser button asks which browser to use. XFCE's keys
# stay as it ships them.
COPY --chown=root:root images/xfce/rootfs/ /
COPY --chown=uremot:uremot images/xfce/home/ /home/uremot/

LABEL org.opencontainers.image.title="XFCE" \
      org.opencontainers.image.description="XFCE in a container, for a person and an AI agent." \
      org.opencontainers.image.documentation="https://github.com/uremot/uremot-images/tree/main/images/xfce"

RUN /usr/local/lib/uremot/list-packages

# Fails the build if the desk user could change what root runs when the desk starts
RUN /usr/local/lib/uremot/check-boot-paths
