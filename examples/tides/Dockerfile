# This project's own desk: UremotOS, what the project needs, and the project running when the desk starts.
ARG BASE_IMAGE=registry.uremot.com/uremot/uremot-os:1.49.0
FROM $BASE_IMAGE

RUN apt-get update && \
    apt-get install -y --no-install-recommends python3-pytest && \
    rm -rf /var/lib/apt/lists/*

# The home folder belongs to whoever uses the desk. A desk gets these files once, when it's made, and a newer version of
# this image doesn't change them there. Programs and settings of your own belong in /opt, /usr/local and /etc.
COPY --chown=uremot:uremot index.html tides.py test_tides.py /home/uremot/tides/

# A file in this folder is a program that the desk starts and keeps running
COPY --chown=root:root --chmod=644 tides.conf /etc/uremot/supervisord/tides.conf

# Fails the build if the desk user could change what root runs when the desk starts
RUN /usr/local/lib/uremot/check-boot-paths
