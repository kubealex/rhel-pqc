# Custom subpolicy: accept only hybrid post-quantum key exchange (ML-KEM + classical ECDH).
# Apply with:  update-crypto-policies --set DEFAULT:PQ-ONLY
# Clients and servers that cannot do ML-KEM are refused (TLS, SSH, and every library that follows crypto-policies).

group = -X25519 -SECP256R1 -X448 -SECP521R1 -SECP384R1 -FFDHE-*
key_exchange = KEM-ECDH
