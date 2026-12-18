#!/bin/bash
# Generate certificates on first start, pick the key-exchange policy, run nginx.
set -euo pipefail
D=/opt/app-root/pqc
cd "$D"

if [[ ! -f mldsa.crt ]]; then
  SAN="subjectAltName=DNS:localhost,DNS:${PQC_HOSTNAME},IP:127.0.0.1"
  # Post-quantum chain: ML-DSA-87 root CA -> ML-DSA-65 server certificate
  openssl genpkey -algorithm ML-DSA-87 -out ca.key
  openssl req -x509 -new -key ca.key -subj "/O=PQC Demo/CN=PQC Demo Root CA" -days 3650 \
    -addext "basicConstraints=critical,CA:TRUE" -addext "keyUsage=critical,keyCertSign,cRLSign" -out ca.crt
  openssl genpkey -algorithm ML-DSA-65 -out mldsa.key
  openssl req -new -key mldsa.key -subj "/O=PQC Demo/CN=${PQC_HOSTNAME}" -out mldsa.csr
  printf '%s\nextendedKeyUsage=serverAuth\n' "$SAN" > ext.cnf
  openssl x509 -req -in mldsa.csr -CA ca.crt -CAkey ca.key -CAcreateserial -days 365 \
    -extfile ext.cnf -out mldsa.crt 2>/dev/null
  # Classical certificate for browsers (they cannot verify ML-DSA certificates yet)
  openssl req -x509 -newkey ec -pkeyopt ec_paramgen_curve:P-256 -nodes -keyout ecdsa.key \
    -subj "/O=PQC Demo/CN=${PQC_HOSTNAME}" -days 365 -addext "$SAN" -out ecdsa.crt 2>/dev/null
  cp ca.crt /opt/app-root/src/ca.crt
  echo "pqc-app: generated ML-DSA chain + ECDSA browser certificate"
fi

if [[ "${PQC_ONLY}" == 1 ]]; then
  echo "ssl_ecdh_curve X25519MLKEM768:SecP256r1MLKEM768:SecP384r1MLKEM1024;" > groups.conf
  echo "pqc-app: PQC_ONLY=1 -> classical key exchange is refused"
else
  : > groups.conf   # follow the image's crypto policy (hybrid preferred, classical allowed)
  echo "pqc-app: following crypto-policies ($(update-crypto-policies --show))"
fi

# Rootless-friendly: keep the pid file in our writable directory
sed 's|^pid .*|pid /opt/app-root/pqc/nginx.pid;|' /etc/nginx/nginx.conf > nginx.conf
exec nginx -c "$D/nginx.conf" -g 'daemon off;'
