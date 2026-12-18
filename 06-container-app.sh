#!/usr/bin/env bash
# Use case 6: a containerized app on UBI 10 that is quantum-safe out of the box.
# The PQC support comes from the container image (OpenSSL 3.5 + crypto-policies),
# not from the application code.
source "$(dirname "$0")/lib.sh"
need podman curl || exit 1
APP_PORT="${APP_PORT:-10443}"
IMG=localhost/pqc-app
NAME=pqc-app
CA="$WORKDIR/app-ca.crt"
URL="https://localhost:$APP_PORT"

start_app() {  # extra podman run args in "$@"
  podman rm -f "$NAME" >/dev/null 2>&1
  run "podman run -d --name $NAME -p $APP_PORT:8443 $* $IMG >/dev/null"
  wait_port "$APP_PORT" && sleep 1
  podman logs "$NAME" 2>&1 | grep '^pqc-app:'
  podman cp "$NAME:/opt/app-root/pqc/ca.crt" "$CA"
}

banner "6. Containerized app: quantum-safe by inheritance"

say "Build a tiny nginx app on the Red Hat UBI 10 nginx image -- no PQC code in the app"
run "cat $(dirname "$0")/app/Containerfile | grep -vE '^\s*#|^\s*$'"
run "podman build -q -t $IMG $(dirname "$0")/app >/dev/null && echo built $IMG"
say "The image carries its own crypto policy with hybrid ML-KEM enabled:"
run "podman run --rm --entrypoint update-crypto-policies $IMG --show"
run "podman run --rm --entrypoint grep $IMG -o 'Groups = [^/]*' /etc/crypto-policies/back-ends/opensslcnf.config"
pause

say "Run it (certificates are generated on first start: ML-DSA chain + ECDSA for browsers)"
start_app
pause

say "A RHEL 10 client (curl) gets hybrid key exchange AND an ML-DSA certificate"
run "curl -sv --cacert $CA $URL/api/tls 2>&1 | grep -E 'SSL connection|^[{].protocol' | sed -E 's/(X25519MLKEM768|id-ml-dsa-65)/${G}${B}\1${N}/g'"
say "A browser (simulated: no ML-DSA support) gets the ECDSA certificate but STILL hybrid ML-KEM"
run "$OPENSSL s_client -connect localhost:$APP_PORT -brief -sigalgs ecdsa_secp256r1_sha256:rsa_pss_rsae_sha256 </dev/null 2>&1 | grep -E 'Signature type|group'"
say "A legacy client is still served, but flagged as classical"
run "curl -sk --curves X25519 $URL/ | grep -oE '<h1>[^<]+' | sed 's/<h1>//'"
pause

say "Clients in containers are quantum-safe too (UBI 10 curl):"
run "podman run --rm --network host -v $CA:/ca.crt:ro,z registry.access.redhat.com/ubi10/ubi \
     curl -sv --cacert /ca.crt $URL/api/tls 2>&1 | grep 'SSL connection'"
pause

say "Enforce PQC with one environment variable: PQC_ONLY=1"
start_app -e PQC_ONLY=1
run "curl -s --cacert $CA $URL/api/tls"
say "Legacy client is now refused:"
run "curl -sk --curves X25519 $URL/ >/dev/null; echo \"curl exit code: \$? (35 = TLS handshake failed)\""
pause

say "Restart in normal mode for the browser demo"
start_app
HOSTIP=$(hostname -I 2>/dev/null | awk '{print $1}')
say "Open https://${HOSTIP:-<host>}:$APP_PORT in Chrome/Firefox/Edge/Safari 26 -> green 'Quantum-safe connection'"
say "(accept the self-signed certificate; open the port if needed: sudo firewall-cmd --add-port=$APP_PORT/tcp)"
say "Stop with: podman rm -f $NAME"
ok "Container demo done"
