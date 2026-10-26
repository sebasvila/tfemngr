#!/bin/sh
set -eu

cert_dir="${TFEM_TLS_DIR:-/certs}"
cert_file="$cert_dir/tls.crt"
key_file="$cert_dir/tls.key"

mkdir -p "$cert_dir"

if [ -s "$cert_file" ] && [ -s "$key_file" ]; then
    echo "TLS certificate already present; leaving it unchanged."
    exit 0
fi

umask 077
openssl req -x509 -nodes -newkey rsa:2048 -days 3650 \
    -subj "/CN=localhost" \
    -addext "subjectAltName=DNS:localhost,IP:127.0.0.1" \
    -keyout "$key_file" \
    -out "$cert_file"
chmod 600 "$key_file"
chmod 644 "$cert_file"
echo "Generated a self-signed development TLS certificate in $cert_dir."
echo "Mount real certificates into /certs for staging or production."
