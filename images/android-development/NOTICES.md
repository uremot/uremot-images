# Android Development desk sources

The list of Debian packages, with WebKitGTK among them, is in `/usr/share/uremot/packages.txt`.
The [Uremot source offer](https://uremot.com/legal/open-source) describes how to obtain sources.

- [APKSim 0.110.0](https://github.com/aglose/apksim/tree/v0.110.0) is distributed under Apache 2.0.
  See `/opt/apksim/LICENSE`, `NOTICE`, `THIRD-PARTY-NOTICES.md` and `licenses/` for the runtime and its dependencies.
  The launcher and scripts in that directory are the original Linux release.
- The native media libraries use [FFmpeg 7.1.5](https://ffmpeg.org/releases/ffmpeg-7.1.5.tar.xz)
  under LGPL 2.1 or later. See `/usr/share/common-licenses/LGPL-2.1`.
  The [native source](https://github.com/aglose/apksim/tree/v0.110.0/native/linux) and
  [build instructions](https://github.com/aglose/apksim/blob/v0.110.0/docker/Dockerfile)
  allow rebuilding and relinking with a modified FFmpeg. The dynamically loaded Ubuntu
  libopenh264-7 2.4.1+dfsg-1 notice is in `/opt/apksim/codecs/copyright`.
- Eclipse Temurin supplies both the [build JDK](https://github.com/adoptium/temurin17-binaries/releases/download/jdk-17.0.21.1%2B2/OpenJDK17U-jdk-sources_17.0.21.1_2.tar.gz)
  and [simulator runtime](https://github.com/adoptium/temurin24-binaries/releases/download/jdk-24.0.2%2B12/OpenJDK24U-jdk-sources_24.0.2_12.tar.gz).
  The release metadata and license files, including GPLv2 with the Classpath Exception, are in
  `/opt/java/build` and `/opt/java/openjdk` under `release` and `legal/`.
- The [Gradle 9.9.4 wrapper](https://github.com/gradle/gradle/tree/v9.9.4) is distributed with
  its Apache 2.0 license at `template/gradle/wrapper/LICENSE` in this directory.
- Google SDK packages, the optional APKSim demonstration APK and project dependencies download
  separately on request. Their respective terms apply. Android is a trademark of Google LLC.
