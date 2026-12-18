#!/usr/bin/env bash
# Use case 10: ML-DSA (FIPS 204) / SLH-DSA (FIPS 205) digital signatures --
# e.g. signing a release artifact, config file or firmware image.
source "$(dirname "$0")/lib.sh"
D="$WORKDIR/sig"; mkdir -p "$D"; cd "$D" || exit 1

banner "10. Post-quantum signatures (ML-DSA / SLH-DSA)"

echo "Release v1.0 - $(date)" > artifact.txt
say "Sign an artifact with ML-DSA-65"
run '$OPENSSL genpkey -algorithm ML-DSA-65 -out signer.key'
run '$OPENSSL pkey -in signer.key -pubout -out signer.pub'
run '$OPENSSL pkeyutl -sign -rawin -inkey signer.key -in artifact.txt -out artifact.sig'
run '$OPENSSL pkeyutl -verify -rawin -pubin -inkey signer.pub -in artifact.txt -sigfile artifact.sig'
pause

say "Tamper with the artifact -> verification must fail"
run 'echo "malicious change" >> artifact.txt'
run '$OPENSSL pkeyutl -verify -rawin -pubin -inkey signer.pub -in artifact.txt -sigfile artifact.sig 2>/dev/null || true'
pause

say "Size comparison: classical vs post-quantum (bytes)"
echo "msg" > m.txt
printf "%-22s %12s %10s\n" "Algorithm" "PubKey(DER)" "Signature"
for alg in RSA:3072 EC:P-256 ED25519 ML-DSA-44 ML-DSA-65 ML-DSA-87 SLH-DSA-SHA2-128s SLH-DSA-SHA2-128f; do
  case $alg in
    RSA:*) $OPENSSL genpkey -algorithm RSA -pkeyopt rsa_keygen_bits:${alg#RSA:} -out k.pem 2>/dev/null ;;
    EC:*)  $OPENSSL genpkey -algorithm EC  -pkeyopt ec_paramgen_curve:${alg#EC:} -out k.pem 2>/dev/null ;;
    *)     $OPENSSL genpkey -algorithm "$alg" -out k.pem 2>/dev/null ;;
  esac || { printf "%-22s %s\n" "$alg" "(not supported)"; continue; }
  case $alg in
    RSA:*|EC:*) $OPENSSL dgst -sha256 -sign k.pem -out s.bin m.txt ;;
    *)          $OPENSSL pkeyutl -sign -rawin -inkey k.pem -in m.txt -out s.bin ;;
  esac 2>/dev/null
  pk=$($OPENSSL pkey -in k.pem -pubout -outform DER | wc -c | tr -d ' ')
  sg=$(wc -c < s.bin | tr -d ' ')
  printf "%-22s %12s %10s\n" "$alg" "$pk" "$sg"
done
say "ML-DSA = general purpose (fast, ~2-5 KB sigs). SLH-DSA = hash-based, conservative"
say "security assumptions, small keys but large/slow signatures -> long-lived roots, firmware."
