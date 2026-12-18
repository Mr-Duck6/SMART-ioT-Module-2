#!/usr/bin/env sh
set -eu
ROOT="$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)"
[ -f "$ROOT/.env" ] || { echo "Copy .env.example to .env first"; exit 1; }
set -a
. "$ROOT/.env"
set +a
mkdir -p "$ROOT/mosquitto/config"
docker run --rm --entrypoint sh --mount "type=bind,source=$(cygpath -w "$ROOT/mosquitto/config"),target=/cfg"" eclipse-mosquitto:2 -c '
  mosquitto_passwd -c -b /cfg/passwords "$1" "$2"
  mosquitto_passwd -b /cfg/passwords "$3" "$4"
  mosquitto_passwd -b /cfg/passwords "$5" "$6"
  chown 1883:1883 /cfg/passwords || true
  chmod 600 /cfg/passwords
' sh "$MOSQ_ADMIN_USER" "$MOSQ_ADMIN_PASSWORD" "$OH_MQTT_USER" "$OH_MQTT_PASSWORD" "$SIM_USER" "$SIM_PASSWORD"
echo "Mosquitto password file generated."
