#!/usr/bin/env bash
# Use case 13: ML-KEM (FIPS 203) key encapsulation -- the replacement for
# RSA/ECDH key exchange that defeats "harvest now, decrypt later".
source "$(dirname "$0")/lib.sh"
D="$WORKDIR/kem"; mkdir -p "$D"; cd "$D" || exit 1

banner "13. ML-KEM key encapsulation (FIPS 203)"

say "Alice generates an ML-KEM-768 key pair and publishes the public key"
run '$OPENSSL genpkey -algorithm ML-KEM-768 -out alice.key'
run '$OPENSSL pkey -in alice.key -pubout -out alice.pub'
run '$OPENSSL pkey -pubin -in alice.pub -text -noout | head -6'
pause

say "Bob ENCAPSULATES with Alice's public key: gets a shared secret + a ciphertext to send"
run '$OPENSSL pkeyutl -encap -pubin -inkey alice.pub -out ciphertext.bin -secret bob_secret.bin'
say "Alice DECAPSULATES the ciphertext with her private key"
run '$OPENSSL pkeyutl -decap -inkey alice.key -in ciphertext.bin -secret alice_secret.bin'
pause

say "Both sides now hold the same 32-byte secret, never sent on the wire:"
run 'xxd -p -c 64 bob_secret.bin; xxd -p -c 64 alice_secret.bin'
if cmp -s bob_secret.bin alice_secret.bin; then ok "Shared secrets match"; else warn "Secrets differ!"; fi

say "Sizes (bytes):"
printf "  public key (raw): %s\n" "$($OPENSSL pkey -pubin -in alice.pub -outform DER | wc -c | tr -d ' ') (DER/SPKI, raw = 1184)"
printf "  ciphertext      : %s\n" "$(wc -c < ciphertext.bin | tr -d ' ')"
printf "  shared secret   : %s\n" "$(wc -c < alice_secret.bin | tr -d ' ')"
say "Compare: an X25519 public key is 32 bytes. PQC costs bandwidth, not much CPU."
