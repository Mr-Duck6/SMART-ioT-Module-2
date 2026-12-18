FROM eclipse-mosquitto:2

USER root

RUN mkdir -p /mosquitto/certs

COPY certs/generated/ca.crt /mosquitto/certs/ca.crt
COPY certs/generated/server.crt /mosquitto/certs/server.crt
COPY certs/generated/server.key /mosquitto/certs/server.key

RUN chown -R mosquitto:mosquitto /mosquitto/certs \
    && chmod 644 /mosquitto/certs/ca.crt \
    && chmod 644 /mosquitto/certs/server.crt \
    && chmod 600 /mosquitto/certs/server.key

USER mosquitto
