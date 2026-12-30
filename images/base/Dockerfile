# The base of every image here: a virtual X display, sound, the video encoders and the scripts that start a desk.
#
# One image serves every machine. It has the encoders for NVIDIA, Intel and AMD and one in software, and the desk picks
# when it starts. It holds none of Uremot's own programs: a desk takes `uremot` and `uremot-webrtc` from its machine.
FROM debian:trixie-slim@sha256:f6b08b09a05725f9431502d3b5714f5c4576e82c1a84fa1debe0c24a7e0c3ec4

# Set by buildx. A plain docker build may leave it empty, which means amd64.
ARG TARGETARCH
# For the images built on this one too: apt never asks.
ENV DEBIAN_FRONTEND=noninteractive

RUN set -eux; \
    # contrib, non-free and its firmware in Debian's own list. A second list of the same archive makes every
    # apt-get update warn. non-free has the Intel video driver.
    sed -i 's/^Components: main$/Components: main contrib non-free non-free-firmware/' \
        /etc/apt/sources.list.d/debian.sources; \
    apt-get update; \
    # Debian's image can be weeks behind its own updates.
    apt-get upgrade -y --no-install-recommends; \
    intel_driver=; \
    if [ "${TARGETARCH:-amd64}" = amd64 ]; then intel_driver=intel-media-va-driver-non-free; fi; \
    apt-get install -y --no-install-recommends \
        # Running the desk. tmux and setpriv (util-linux) are for an AI agent's terminal.
        ca-certificates \
        curl \
        supervisor \
        tmux \
        util-linux \
        wget \
        zip \
        # Display, sound and message bus
        dbus \
        dbus-x11 \
        pulseaudio \
        xserver-xorg-video-dummy \
        # Input and clipboard tools
        xclip \
        xdotool \
        # Libraries our streaming program links
        libcairo2 \
        libgtk-3-0t64 \
        libopus0 \
        libpipewire-0.3-0t64 \
        libvpx9 \
        libxcb1 \
        libxcvt0 \
        libxdo3 \
        libxext6 \
        libxfixes3 \
        libxrandr2 \
        libxtst6 \
        libxv1 \
        libyuv0 \
        # OpenGL and Vulkan, software rendering included. NVIDIA's container toolkit adds NVIDIA's own libraries at
        # run time. Firefox looks for the graphics card with libpci3.
        libegl1 \
        libgl1 \
        libgles2 \
        libglu1-mesa \
        libpci3 \
        libvulkan1 \
        mesa-utils \
        mesa-vulkan-drivers \
        vdpauinfo \
        vulkan-tools \
        # Video encoding on Intel and AMD
        libva2 \
        mesa-va-drivers \
        vainfo \
        $intel_driver \
        # GStreamer
        gstreamer1.0-plugins-bad \
        gstreamer1.0-plugins-base \
        gstreamer1.0-plugins-good \
        gstreamer1.0-pulseaudio \
        # Fonts. Liberation has the widths of Arial, Helvetica, Times and Courier: without it Chromium draws pages
        # that name those with wrong spacing. DejaVu is what a program gets when it names none. The rest are emoji and
        # the Chinese, Japanese, Korean and Indian scripts.
        fonts-arphic-ukai \
        fonts-arphic-uming \
        fonts-dejavu-core \
        fonts-indic \
        fonts-ipafont-gothic \
        fonts-ipafont-mincho \
        fonts-liberation \
        fonts-noto-color-emoji \
        fonts-takao-mincho \
        fonts-unfonts-core \
        fonts-wqy-microhei \
        fonts-wqy-zenhei \
        xfonts-intl-chinese \
        xfonts-wqy; \
    rm -rf /var/lib/apt/lists/*

# VirtualGL lets a program on the virtual display draw with the graphics card
ARG VIRTUALGL_VERSION=3.1.4
RUN set -eux; \
    apt-get update; \
    case "${VIRTUALGL_VERSION}:${TARGETARCH:-amd64}" in \
        3.1.4:amd64) virtualgl_sha=02edc6b599571c385389af1a006f07a70c298e1d97c580a9bfd4b39d835c51e6 ;; \
        3.1.4:arm64) virtualgl_sha=5583e08ee5694d14c6ea0f25d2cfd73fa6d5077869c6645c334a948265a777bb ;; \
        *) echo "Unpinned VirtualGL version or architecture" >&2; exit 1 ;; \
    esac; \
    wget "https://github.com/VirtualGL/virtualgl/releases/download/${VIRTUALGL_VERSION}/virtualgl_${VIRTUALGL_VERSION}_${TARGETARCH:-amd64}.deb"; \
    printf '%s  %s\n' "$virtualgl_sha" "virtualgl_${VIRTUALGL_VERSION}_${TARGETARCH:-amd64}.deb" | sha256sum -c -; \
    apt-get install -y --no-install-recommends ./virtualgl_${VIRTUALGL_VERSION}_${TARGETARCH:-amd64}.deb; \
    # Its licence texts: Debian's slim image leaves out everything in /usr/share/doc that isn't named copyright.
    dpkg-deb --fsys-tarfile "virtualgl_${VIRTUALGL_VERSION}_${TARGETARCH:-amd64}.deb" \
        | tar -x -C / --wildcards './usr/share/doc/virtualgl*/L*.txt'; \
    rm -f "virtualgl_${VIRTUALGL_VERSION}_${TARGETARCH:-amd64}.deb"; \
    for faker in libdlfaker.so libvglfaker.so; do \
        faker_path="$(dpkg -L virtualgl | awk -F/ -v name="$faker" '$NF == name')"; \
        test -f "$faker_path"; \
        test ! -u "$faker_path"; \
    done; \
    apt-get clean -y; \
    rm -rf /var/lib/apt/lists/* /var/cache/apt/*

# These make the EGL and Vulkan loaders try NVIDIA's libraries. The loaders skip them when the libraries aren't there.
RUN set -eux; \
    install -d /etc/vulkan/icd.d /usr/share/glvnd/egl_vendor.d; \
    echo '{"file_format_version": "1.0.0", "ICD": {"library_path": "libEGL_nvidia.so.0"}}' \
        > /usr/share/glvnd/egl_vendor.d/10_nvidia.json; \
    api_version="$(dpkg-query -W -f '${source:Upstream-Version}' libvulkan1 | grep -oE '^[0-9]+\.[0-9]+\.[0-9]+')"; \
    printf '{"file_format_version": "1.0.0", "ICD": {"library_path": "%s", "api_version": "%s"}}\n' \
        libGLX_nvidia.so.0 "$api_version" > /etc/vulkan/icd.d/nvidia_icd.json

# The desk user
RUN set -eux; \
    groupadd --gid 1000 uremot; \
    useradd --uid 1000 --gid uremot --groups audio,video,pulse --create-home --shell /bin/bash uremot

# Folders. X runs as the desk user and can't make its socket folder itself. Root's supervisord opens the logs, so the
# desk user must not be able to put a link among them. A volume may be mounted at the agent's folder: a new one takes that
# folder's owner and mode.
RUN set -eux; \
    install -d -m 1777 /tmp/.X11-unix; \
    install -d -m 755 /etc/uremot /etc/uremot/supervisord /run/dbus /var/log/uremot; \
    install -d -m 755 -o uremot -g uremot /home/uremot/.config /var/lib/uremot; \
    install -d -m 700 -o uremot -g uremot \
        /tmp/runtime-uremot \
        /home/uremot/.local \
        /home/uremot/.local/share \
        /home/uremot/.local/share/uremot \
        /home/uremot/.local/share/uremot/agent

# Every image keeps its files in two folders, at the paths they have in the image: rootfs/ for root's, home/ for the desk
# user's. Their modes come from the checkout, which scripts/build.sh sets right first.
COPY --chown=root:root images/base/rootfs/ /

# The desk's own `uremot` programs: none yet. `version` says that this desk updates itself, and what its image brings.
RUN install -d -m 755 /usr/local/lib/uremot/programs; \
    printf 'none\n' > /usr/local/lib/uremot/version
# `live` says that a desk of this image takes its programs from its machine, at /opt/uremot. `needs` is the oldest version
# these scripts work with. Raise it when a script calls something newer. An App with its own way of getting the programs
# drops both labels.
LABEL uremot.runtime.live="1" uremot.runtime.needs="1.3.45"
LABEL org.opencontainers.image.source="https://github.com/uremot/uremot-images" \
      org.opencontainers.image.url="https://uremot.com" \
      org.opencontainers.image.vendor="Uremot"
LABEL org.opencontainers.image.title="Uremot base" \
      org.opencontainers.image.description="The base of every Uremot desk: a virtual display, sound, video encoders and what starts a desk." \
      org.opencontainers.image.documentation="https://github.com/uremot/uremot-images/tree/main/images/base"

ENV USER=uremot \
    DISPLAY=:99.0 \
    DISPLAY_MODE=virtual \
    PULSE_SERVER=unix:/tmp/pulseaudio.socket \
    XDG_RUNTIME_DIR=/tmp/runtime-uremot \
    VGL_DISPLAY=egl

# NVIDIA_VISIBLE_DEVICES and NVIDIA_DRIVER_CAPABILITIES are unset on purpose: whoever starts the desk decides whether it
# gets the graphics card.

# Tells the platform that a desk of this image can take a new key while it runs
RUN touch /etc/uremot/rekey

RUN /usr/local/lib/uremot/list-packages

# Fails the build if the desk user could change what root runs when the desk starts
RUN /usr/local/lib/uremot/check-boot-paths

# Root runs it with the image's PATH, so every command has its full path
HEALTHCHECK --interval=30s --timeout=10s --start-period=5s --retries=3 \
    CMD PATH=/usr/sbin:/usr/bin:/sbin:/bin /usr/bin/supervisorctl -c /etc/uremot/supervisord.conf status uremot \
        | /usr/bin/grep -q RUNNING || exit 1

CMD ["/usr/bin/entrypoint.sh"]
