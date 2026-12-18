#!/usr/bin/env bash
# Use case 12: performance -- "Is PQC slow?" (Spoiler: ML-KEM is faster than RSA/ECDH.)
source "$(dirname "$0")/lib.sh"
SECS="${SPEED_SECS:-2}"

banner "12. Performance: classical vs post-quantum"

say "Key exchange / KEM"
run "$OPENSSL speed -seconds $SECS ML-KEM-768 ecdhx25519 ecdhp256 2>/dev/null | grep -vE '^(version|built|options|compiler|CPUINFO)'"
pause

say "Signatures"
run "$OPENSSL speed -seconds $SECS ML-DSA-65 ecdsap256 ed25519 rsa3072 2>/dev/null | grep -vE '^(version|built|options|compiler|CPUINFO)'"
say "Takeaway: ML-KEM and ML-DSA are CPU-competitive; the real cost is larger keys/signatures on the wire."
