#!/usr/bin/env bash
# Use case 9: a fully post-quantum X.509 PKI (ML-DSA CA + server cert).
source "$(dirname "$0")/lib.sh"
D="$WORKDIR/pki"; mkdir -p "$D"; cd "$D" || exit 1

banner "9. Post-quantum PKI: ML-DSA certificate authority"

say "Root CA with ML-DSA-87 (highest security level, long-lived)"
run '$OPENSSL genpkey -algorithm ML-DSA-87 -out ca.key'
run '$OPENSSL req -x509 -new -key ca.key -subj "/O=PQC Demo/CN=PQC Demo Root CA" -days 3650 \
     -addext "basicConstraints=critical,CA:TRUE" -addext "keyUsage=critical,keyCertSign,cRLSign" -out ca.crt'
pause

say "Server key + CSR with ML-DSA-65, signed by the CA"
run '$OPENSSL genpkey -algorithm ML-DSA-65 -out server.key'
run '$OPENSSL req -new -key server.key -subj "/O=PQC Demo/CN=localhost" -out server.csr'
printf "subjectAltName=DNS:localhost,IP:127.0.0.1\nkeyUsage=critical,digitalSignature\nextendedKeyUsage=serverAuth\n" > server.ext
run '$OPENSSL x509 -req -in server.csr -CA ca.crt -CAkey ca.key -CAcreateserial -days 365 -extfile server.ext -out server.crt'
pause

say "Inspect: note the ML-DSA public key and signature algorithms"
run '$OPENSSL x509 -in server.crt -noout -text | grep -E "Signature Algorithm|Public Key Algorithm|Subject:|Issuer:" | sort -u'
run '$OPENSSL verify -CAfile ca.crt server.crt'
say "Certificate sizes (bytes): CA=$(wc -c < ca.crt | tr -d ' ')  server=$(wc -c < server.crt | tr -d ' ')  (an ECDSA P-256 cert is ~700)"
ok "PKI ready in $D (used by the TLS demo)"
