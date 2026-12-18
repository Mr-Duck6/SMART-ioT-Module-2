
#!/usr/bin/env sh
set -eu

ROOT="$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)"
OUT="$ROOT/certs/generated"

mkdir -p "$OUT"

# Convert Git Bash path to Windows path for Docker Desktop
WIN_OUT="$(cygpath -w "$OUT" | sed 's#\\#/#g')"

docker run --rm \
  --entrypoint sh \
  -v "$WIN_OUT:/out" \
  alpine/openssl -c '
    set -e

    mkdir -p /out

    openssl genrsa -out /out/ca.key 4096

    openssl req -x509 -new -nodes \
      -key /out/ca.key \
      -sha256 -days 3650 \
      -subj "/CN=ColdStorage-Local-CA" \
      -out /out/ca.crt

    openssl genrsa -out /out/server.key 2048

    openssl req -new \
      -key /out/server.key \
      -subj "/CN=mosquitto" \
      -out /out/server.csr

    printf "subjectAltName=DNS:mosquitto,DNS:localhost,IP:127.0.0.1\nextendedKeyUsage=serverAuth\n" > /out/server.ext

    openssl x509 -req \
      -in /out/server.csr \
      -CA /out/ca.crt \
      -CAkey /out/ca.key \
      -CAcreateserial \
      -out /out/server.crt \
      -days 825 -sha256 \
      -extfile /out/server.ext

    chmod 644 /out/ca.crt /out/server.crt
    chmod 600 /out/ca.key /out/server.key
  '

echo "CA and Mosquitto TLS certificate created in certs/generated"
