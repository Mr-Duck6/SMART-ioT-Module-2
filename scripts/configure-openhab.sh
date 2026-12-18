#!/usr/bin/env sh
set -eu

ROOT="$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)"

cp "$ROOT/openhab/conf/things/coldstorage.things.template" \
   "$ROOT/openhab/conf/things/coldstorage.things"

echo "openHAB MQTT bridge configuration generated."