# The stand-ins run in the app's image. Only a Sendspin server needs PyAV too.
ARG APP_IMAGE
FROM ${APP_IMAGE}
USER root
RUN /usr/local/bin/python -m pip install --quiet --no-cache-dir --target /extra av
ENV PYTHONPATH=/extra
COPY *.py /tests/
ENTRYPOINT ["sh", "-c", "mkdir -p /state && exec python /tests/\"$0\" \"$@\""]
HEALTHCHECK NONE
