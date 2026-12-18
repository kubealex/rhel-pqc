#!/bin/bash
# TLS service of a simulated fleet host. Restarted in place (kill the PID) when the policy changes.
set -u
if [[ -n "${POLICY}" && ! -f /etc/pqc-policy-set ]]; then
  update-crypto-policies --set "$POLICY" >/dev/null && touch /etc/pqc-policy-set
fi
if [[ ! -f /etc/pki/tls/private/svc.key ]]; then
  # Classical ECDSA certificate, like most servers today: only the key exchange changes in this demo
  openssl req -x509 -newkey ec -pkeyopt ec_paramgen_curve:P-256 -nodes -days 365 \
    -keyout /etc/pki/tls/private/svc.key -out /etc/pki/tls/certs/svc.crt \
    -subj "/O=PQC Demo/CN=${HOSTNAME}" 2>/dev/null
fi
trap 'kill $(cat /run/pqc-service.pid) 2>/dev/null; exit 0' TERM INT
while :; do
  openssl s_server -accept 4433 -cert /etc/pki/tls/certs/svc.crt -key /etc/pki/tls/private/svc.key -www -quiet &
  echo $! > /run/pqc-service.pid
  wait
done
