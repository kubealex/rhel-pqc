#!/usr/bin/env bash
# Use case 7: protect an application you cannot change with a "PQ front door".
# A legacy app speaks only TLS 1.2 with classical key exchange. An nginx reverse
# proxy on UBI 10 sits in front of it, accepts ONLY hybrid ML-KEM from clients and
# forwards to the app on a private podman network. The exposed leg (the one that
# can be recorded on the internet) becomes quantum-safe without touching the app.
source "$(dirname "$0")/lib.sh"
need podman curl || exit 1
FRONT_PORT="${FRONT_PORT:-11443}"
D="$WORKDIR/frontdoor"; mkdir -p "$D"
IMG=registry.access.redhat.com/ubi10/nginx-126
NET=pqc-net

banner "7. Protect: a PQ front door for an app you cannot change"
podman rm -f -t 1 pqc-front-door pqc-legacy-app >/dev/null 2>&1
podman network exists $NET || podman network create $NET >/dev/null
# Demo certificates (classical ECDSA: this use case is about key exchange).
# Keys are made world-readable so the rootless nginx user (uid 1001) can read them: demo only.
for n in legacy front; do
  $OPENSSL req -x509 -newkey ec -pkeyopt ec_paramgen_curve:P-256 -nodes -days 365 -keyout "$D/$n.key" -out "$D/$n.crt" \
    -subj "/O=PQC Demo/CN=pqc-$n" -addext "subjectAltName=DNS:pqc-legacy-app,DNS:localhost" 2>/dev/null
  chmod 644 "$D/$n.key"
done

say "The legacy app: TLS 1.2, classical key exchange only (think old middleware or a vendor appliance)"
run "grep -E 'ssl_protocols|ssl_ecdh_curve' $KITDIR/frontdoor/legacy-app.conf"
podman run -d --name pqc-legacy-app --network $NET -v "$KITDIR/frontdoor/legacy-app.conf:/opt/app-root/etc/nginx.d/legacy.conf:ro,Z" \
  -v "$D:/certs:ro,Z" $IMG nginx -g 'daemon off;' >/dev/null
sleep 2
say "Seen from inside the network, it is classical:"
run "podman run --rm --network $NET --entrypoint openssl localhost/pqc-app s_client -connect pqc-legacy-app:9443 -brief </dev/null 2>&1 | grep -E 'Protocol|Temp Key'"
pause

say "The front door: nginx on UBI 10, hybrid ML-KEM ONLY towards clients, proxying to the legacy app"
run "grep -E 'ssl_protocols|ssl_ecdh_curve|proxy_pass' $KITDIR/frontdoor/front-door.conf"
run "podman run -d --name pqc-front-door --network $NET -p $FRONT_PORT:8443 -v $KITDIR/frontdoor/front-door.conf:/opt/app-root/etc/nginx.d/front.conf:ro,Z -v $D:/certs:ro,Z $IMG nginx -g 'daemon off;' >/dev/null"
wait_tls "$FRONT_PORT" || { warn "front door did not start"; podman logs pqc-front-door | tail -5; exit 1; }
pause

say "A RHEL 10 client reaches the legacy app through the front door"
run "curl -sv --cacert $D/front.crt https://localhost:$FRONT_PORT/ 2>&1 | grep -E 'SSL connection|X-Front-Door|^Hello' | sed -E 's/(X25519MLKEM768)/${G}${B}\1${N}/g'"
say "A classical-only client is refused at the door:"
run "curl -s --cacert $D/front.crt --curves X25519 https://localhost:$FRONT_PORT/ >/dev/null; echo \"curl exit code: \$? (35 = TLS handshake failed)\""
pause

say "Result: the internet-facing leg is quantum-safe, the legacy app is untouched."
say "The internal leg is still classical: keep it on a trusted segment and put the app on the migration backlog."
ok "Front door demo done (cleanup: podman rm -f pqc-front-door pqc-legacy-app; podman network rm $NET)"
