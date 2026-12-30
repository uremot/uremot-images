# The published image to build on. build.sh uses the local one instead.
ARG BASE_IMAGE=registry.uremot.com/uremot/base:1.48.0
FROM $BASE_IMAGE

# Debian's Chromium has no Widevine, whose licence doesn't let us redistribute it.
RUN set -eux; \
    apt-get update; \
    apt-get install -y --no-install-recommends \
        chromium \
        openbox; \
    rm -rf /var/lib/apt/lists/*

COPY --chown=root:root images/chromium/rootfs/ shared/openbox/ /
# Preferences: Chromium leaves its window buttons to openbox, which draws none. With no panel, a minimized window would
# look gone. There is no policy for this.
COPY --chown=uremot:uremot images/chromium/home/ /home/uremot/

LABEL org.opencontainers.image.title="Chromium" \
      org.opencontainers.image.description="One Chromium window on its own desk, for a person and an AI agent." \
      org.opencontainers.image.documentation="https://github.com/uremot/uremot-images/tree/main/images/chromium"

RUN /usr/local/lib/uremot/list-packages

# Fails the build if the desk user could change what root runs when the desk starts
RUN /usr/local/lib/uremot/check-boot-paths
