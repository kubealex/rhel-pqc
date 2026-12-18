#!/usr/bin/env bash
# Use case 4: TLS 1.3 with hybrid PQ key exchange (X25519MLKEM768) and
# ML-DSA authentication -- protects web/API traffic against harvest-now-decrypt-later.
source "$(dirname "$0")/lib.sh"
P="$WORKDIR/pki"
[[ -f "$P/server.crt" ]] || DEMO_AUTO=1 "$(dirname "$0")/09-pq-pki.sh" >/dev/null
cd "$P" || exit 1

SRV_PID=""
cleanup() { [[ -n "$SRV_PID" ]] && kill "$SRV_PID" 2>/dev/null; wait "$SRV_PID" 2>/dev/null; SRV_PID=""; }
trap cleanup EXIT

start_server() {  # extra s_server args in "$@"
  cleanup
  if (exec 3<>"/dev/tcp/127.0.0.1/$TLS_PORT") 2>/dev/null; then
    warn "port $TLS_PORT already in use by another service -- rerun with TLS_PORT=<free port>"; exit 1
  fi
  $OPENSSL s_server -accept "$TLS_PORT" -cert server.crt -key server.key -www -quiet "$@" >/dev/null 2>&1 &
  SRV_PID=$!
  wait_port "$TLS_PORT" || { warn "server did not start"; exit 1; }
}

client() {  # extra s_client args in "$@"
  echo "${B}\$ openssl s_client -connect localhost:$TLS_PORT -CAfile ca.crt -brief $*${N}"
  $OPENSSL s_client -connect "localhost:$TLS_PORT" -CAfile ca.crt -brief "$@" </dev/null 2>&1 \
    | grep -E "Protocol|Ciphersuite|Peer certificate|group|Temp Key|Signature type|Verification|alert" \
    | sed -E "s/(X25519MLKEM768|SecP256r1MLKEM768|SecP384r1MLKEM1024|MLKEM[0-9]+|mldsa[0-9]+|ML-DSA-[0-9]+)/${G}${B}\1${N}/g"
}

banner "4. TLS 1.3: hybrid ML-KEM key exchange + ML-DSA certificate"

say "Server uses the ML-DSA certificate and the system crypto policy defaults"
start_server
client
say "-> key exchange is hybrid X25519 + ML-KEM-768; server authenticated with ML-DSA"
pause

say "A legacy client that only offers classical X25519 still connects (crypto-agility, no flag day)"
client -groups X25519
pause

say "Now enforce PQ on the server: only hybrid groups allowed"
start_server -groups X25519MLKEM768:SecP256r1MLKEM768
say "PQ-capable client:"
client
say "Classical-only client is refused:"
client -groups X25519
say "-> handshake failure (alert 40): the server refuses non-PQ key exchange"
pause

say "Pure post-quantum key exchange (no classical part). Not in the DEFAULT policy group list,"
say "but available when both sides explicitly opt in (e.g. CNSA 2.0 style ML-KEM-only):"
start_server -groups MLKEM768
client -groups MLKEM768
pause

if command -v curl >/dev/null; then
  say "Everyday tools inherit this automatically -- curl:"
  start_server
  run "curl -sv --cacert ca.crt https://localhost:$TLS_PORT/ -o /dev/null 2>&1 | grep -iE 'SSL connection|group|mlkem|mldsa'"
fi
ok "TLS demo done"
