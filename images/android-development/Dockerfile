# The published image to build on. build.sh uses the local one instead.
ARG BASE_IMAGE=registry.uremot.com/uremot/uremot-os:1.49.0
FROM ghcr.io/aglose/apksim:0.110.0@sha256:3b92eacab2dbd4b9d294a0a6756246b9cb4fc6ac6c8d68b1452de031f29d7799 AS simulator
FROM eclipse-temurin:17-jdk-noble@sha256:e1023fefc4dc08fe5d48911edd23a43534c131cd06565857761a6485c59066c4 AS buildjdk
FROM $BASE_IMAGE

# What APKSim loads when it needs it: encoders for sound and video, and WebKit with a screen of its own for the web pages
# in an app.
RUN set -eux; \
    apt-get update; \
    apt-get install -y --no-install-recommends \
        libopus0 \
        libvpx9 \
        libwebkit2gtk-4.1-0 \
        libxtst6 \
        tzdata-legacy \
        xvfb; \
    rm -rf /var/lib/apt/lists/*

# APKSim's trained cache needs its own Java 24 runtime in the original location.
# Use a separate JDK for Gradle. Google's SDK is installed by each desk user.
COPY --from=simulator /opt/java/openjdk /opt/java/openjdk
COPY --from=simulator /opt/apksim /opt/apksim
# APKSim is built for this OpenH264. With Debian's 2.6.0 it opens the library and then crashes on the first frame.
COPY --from=simulator /usr/lib/x86_64-linux-gnu/libopenh264.so.2.4.1 /opt/apksim/codecs/libopenh264.so.7
COPY --from=simulator /usr/share/doc/libopenh264-7/copyright /opt/apksim/codecs/copyright
COPY --from=buildjdk /opt/java/openjdk /opt/java/build
ENV APKSIM_JAVA=/opt/java/openjdk/bin/java \
    APKSIM_HOME=/home/uremot/.local/state/apksim \
    JAVA_HOME=/opt/java/build \
    ANDROID_HOME=/home/uremot/Android/Sdk
ENV PATH="/opt/java/build/bin:${PATH}"

# Only the starter's verified wrapper belongs in the image. Keep its license
# with generated projects. Gradle itself follows the project's distribution pin.
COPY --chown=root:root images/android-development/rootfs/ /
RUN set -eu; mkdir -p /opt/android/template/gradle/wrapper; cd /opt/android/template; \
    base=https://raw.githubusercontent.com/gradle/gradle/v9.9.4; \
    for path in gradlew gradlew.bat gradle/wrapper/gradle-wrapper.jar; do \
        curl --proto '=https' -fsSL --retry 3 "$base/$path" -o "$path"; \
    done; \
    curl --proto '=https' -fsSL --retry 3 "$base/LICENSE" -o gradle/wrapper/LICENSE

COPY --chown=root:root images/android-development/UREMOT.md images/android-development/NOTICES.md /opt/android/
RUN set -eu; test "$(dpkg --print-architecture)" = amd64; \
    (cd /opt/android/template && sha256sum -c ../gradle.sha256 && chmod 755 gradlew); \
    chmod 755 /opt/android; chmod -R go-w /opt/android/template; \
    install -d -m 700 -o uremot -g uremot /home/uremot/APKs; \
    for name in doctor new build run; do ln -s android-tool "/usr/local/bin/android-$name"; done; \
    for tool in instrument.py snapshot.py drive.py; do ln -s apksim "/usr/local/bin/$tool"; done; \
    for tool in curl unzip flock python3 firefox-esr alacritty less jq; do command -v "$tool"; done; \
    test ! -e "$ANDROID_HOME"; test -s /opt/apksim/THIRD-PARTY-NOTICES.md; \
    runuser -u uremot -- /opt/java/build/bin/javac -version; \
    runuser -u uremot -- apksim --version; \
    runuser -u uremot -- apksim mcp --help >/dev/null; \
    runuser -u uremot -- instrument.py --help >/dev/null; \
    runuser -u uremot -- sh -ec 'tmp=$(mktemp -d); cd "$tmp"; android-new Check; test -x Check/gradlew; rm -rf -- "$tmp"'; \
    runuser -u uremot -- android-check --help >/dev/null; \
    if ldd /opt/apksim/work/runtime/*.so | grep 'not found'; then exit 1; fi

LABEL org.opencontainers.image.title="Android Development" \
      org.opencontainers.image.description="Build Android apps and try them in a simulator, for a person and an AI agent. x86-64 only." \
      org.opencontainers.image.documentation="https://github.com/uremot/uremot-images/tree/main/images/android-development"

RUN /usr/local/lib/uremot/list-packages

# Fails the build if the desk user could change what root runs when the desk starts
RUN /usr/local/lib/uremot/check-boot-paths
