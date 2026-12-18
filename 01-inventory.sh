#!/usr/bin/env bash
# Use case 1: "What PQC does this RHEL system support out of the box?"
source "$(dirname "$0")/lib.sh"

banner "1. PQC inventory of this system"

say "OS and crypto package versions"
run 'cat /etc/redhat-release'
run 'rpm -q openssl openssh crypto-policies gnutls nss 2>/dev/null'
run '$OPENSSL version'
say "FIPS mode (1 = enabled):"
run 'cat /proc/sys/crypto/fips_enabled 2>/dev/null || echo n/a'
pause

say "NIST PQC standards in OpenSSL: FIPS 203 (ML-KEM), FIPS 204 (ML-DSA), FIPS 205 (SLH-DSA)"
run '$OPENSSL list -kem-algorithms | grep -iE "ml-?kem"'
run '$OPENSSL list -signature-algorithms | grep -iE "ml-?dsa|slh-?dsa" | head -20'
say "TLS key-exchange groups (hybrids like X25519MLKEM768 combine classical + PQ):"
run '$OPENSSL list -tls-groups 2>/dev/null | tr ":" "\n" | grep -i mlkem || echo "(openssl list -tls-groups not available)"'
pause

say "System-wide crypto policy -- PQC is enabled centrally, not per application"
run 'update-crypto-policies --show'
run 'grep -iE "mlkem|mldsa" /etc/crypto-policies/back-ends/opensslcnf.config'
run 'grep -iE "mlkem" /etc/crypto-policies/back-ends/openssh.config'
run 'grep -iE "mlkem|mldsa" /etc/crypto-policies/back-ends/gnutls.config | head'
pause

say "Other stacks:"
run 'ssh -Q kex | grep -iE "mlkem|sntrup"'
run 'command -v gnutls-cli >/dev/null && gnutls-cli --list | grep -iE "mlkem|ml-dsa" | head || echo "gnutls-cli not installed (dnf install gnutls-utils)"'
ok "Inventory done"
