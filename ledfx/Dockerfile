# LedFx's own image, and nginx between Home Assistant and LedFx.
ARG LEDFX_IMAGE=ghcr.io/ledfx/ledfx
ARG LEDFX_VERSION=edge-ecdd09a73a46dc6ca7bc49be14687519f9fd022b
FROM ${LEDFX_IMAGE}:${LEDFX_VERSION}

# The settings folder belongs to root in Home Assistant.
USER root
ENV HOME=/root
RUN apt-get update \
    && apt-get install -y --no-install-recommends nginx-light \
    && rm -rf /var/lib/apt/lists/*
COPY home_assistant.py nginx.conf /app/
# Python's own modules, compiled. AppArmor lets the app save none of that, so each start
# and each look at its health would compile them again.
RUN python -m compileall -q "$(python -c 'import sysconfig; print(sysconfig.get_path("stdlib"))')"

ENV LEDFX_HTTP_ADDRESS_FILE=/tmp/ledfx-address
HEALTHCHECK --interval=60s --timeout=10s --start-period=120s \
    CMD ["python", "/app/home_assistant.py", "--is-healthy"]
# Not the SIGINT of LedFx's image: home_assistant.py passes this one on.
STOPSIGNAL SIGTERM
ENTRYPOINT ["python", "/app/home_assistant.py"]

ARG BUILD_VERSION=dev
ARG BUILD_ARCH=amd64
LABEL \
    io.hass.type="app" \
    io.hass.version="${BUILD_VERSION}" \
    io.hass.arch="${BUILD_ARCH}" \
    org.opencontainers.image.title="LedFx for Home Assistant" \
    org.opencontainers.image.source="https://github.com/LedFx/home-assistant-app"
