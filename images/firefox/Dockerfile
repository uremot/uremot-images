# The published image to build on. build.sh uses the local one instead.
ARG BASE_IMAGE=registry.uremot.com/uremot/base:1.47.0
FROM $BASE_IMAGE

RUN set -eux; \
    apt-get update; \
    apt-get install -y --no-install-recommends \
        firefox-esr \
        openbox; \
    rm -rf /var/lib/apt/lists/*

COPY --chown=root:root images/firefox/rootfs/ shared/firefox/ shared/openbox/ /

LABEL org.opencontainers.image.title="Firefox" \
      org.opencontainers.image.description="One Firefox window on its own desk, for a person and an AI agent." \
      org.opencontainers.image.documentation="https://github.com/uremot/uremot-images/tree/main/images/firefox"

RUN /usr/local/lib/uremot/list-packages

# Fails the build if the desk user could change what root runs when the desk starts
RUN /usr/local/lib/uremot/check-boot-paths
