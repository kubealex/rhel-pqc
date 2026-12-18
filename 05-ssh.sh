#!/usr/bin/env bash
# Use case 5: OpenSSH with hybrid PQ key exchange (mlkem768x25519-sha256).
# Needs a reachable sshd. Key exchange happens BEFORE authentication, so no
# credentials are needed to show the negotiated algorithm.
source "$(dirname "$0")/lib.sh"
TARGET="${SSH_TARGET:-localhost}"
SSHOPTS="-v -o BatchMode=yes -o StrictHostKeyChecking=no -o UserKnownHostsFile=/dev/null -o ConnectTimeout=5"

banner "5. OpenSSH: hybrid ML-KEM key exchange"

say "Client-supported PQ key exchange methods"
run 'ssh -Q kex | grep -iE "mlkem|sntrup"'
say "Effective client preference order, from the system crypto policy:"
run "ssh -G $TARGET | grep -i '^kexalgorithms' | tr ',' '\n' | head -5"
pause

say "Connect to $TARGET and look at the negotiated key exchange"
systemctl is-active --quiet sshd 2>/dev/null || [[ "$TARGET" != localhost ]] || say "(sshd not running: sudo systemctl start sshd)"
run "ssh $SSHOPTS $TARGET true 2>&1 | grep -E 'kex: algorithm|Remote protocol version' | sed -E 's/(mlkem[^ ]*)/${G}${B}\1${N}/'"
pause

say "Force a classical-only exchange for comparison"
run "ssh $SSHOPTS -o KexAlgorithms=curve25519-sha256 $TARGET true 2>&1 | grep 'kex: algorithm'"
say "Note: SSH *host/user keys* are still classical (Ed25519/ECDSA/RSA). Key exchange is what"
say "harvest-now-decrypt-later attacks target, so it is migrated first."
