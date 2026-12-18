
#!/usr/bin/env sh
set -eu

PYTHON="${PYTHON:-python}"

"$PYTHON" -m py_compile simulator/devices.py
docker compose config --quiet

echo "Static checks passed."
