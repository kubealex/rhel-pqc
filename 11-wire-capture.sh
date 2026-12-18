#!/usr/bin/env bash
# Use case 11 (optional, needs root + tcpdump + wireshark-cli):
# show on the wire what a hybrid PQ ClientHello looks like vs a classical one.
source "$(dirname "$0")/lib.sh"
need tcpdump tshark || { say "sudo dnf install tcpdump wireshark-cli"; exit 1; }
[[ $EUID -eq 0 ]] || { warn "run as root (sudo -E $0)"; exit 1; }
P="$WORKDIR/pki"
[[ -f "$P/server.crt" ]] || DEMO_AUTO=1 "$(dirname "$0")/09-pq-pki.sh" >/dev/null
cd "$P" || exit 1
PCAP="$WORKDIR/tls.pcap"

banner "11. On the wire: hybrid vs classical TLS handshake"

$OPENSSL s_server -accept "$TLS_PORT" -cert server.crt -key server.key -www -quiet >/dev/null 2>&1 &
SRV=$!
wait_port "$TLS_PORT"; sleep 0.5
kill -0 $SRV 2>/dev/null || { warn "s_server failed (port $TLS_PORT busy? use TLS_PORT=...)"; exit 1; }
tcpdump -i lo -U -w "$PCAP" "tcp port $TLS_PORT" 2>/dev/null &
DUMP=$!; sleep 1

$OPENSSL s_client -connect "localhost:$TLS_PORT" -CAfile ca.crt </dev/null >/dev/null 2>&1                    # hybrid
$OPENSSL s_client -connect "localhost:$TLS_PORT" -CAfile ca.crt -groups X25519 </dev/null >/dev/null 2>&1      # classical
sleep 1; kill $DUMP $SRV 2>/dev/null; wait 2>/dev/null

say "ClientHello: key_share group(s) and key size. 4588 (0x11ec) = X25519MLKEM768, 29 = X25519"
run "tshark -r $PCAP -Y 'tls.handshake.type==1' -T fields -E header=y \
     -e frame.number -e tls.handshake.length \
     -e tls.handshake.extensions_key_share_group -e tls.handshake.extensions_key_share_key_exchange_length 2>/dev/null"
say "Hybrid ClientHello carries a ~1216-byte key share (1184 ML-KEM + 32 X25519) instead of 32 bytes."
say "The PQ client sends BOTH a hybrid and a plain X25519 share, so a legacy server can answer without a retry."
say "Capture saved to $PCAP -- open it in Wireshark for the visual."
