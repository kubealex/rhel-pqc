#!/usr/bin/env bash
# Run the whole demo in migration order. DEMO_AUTO=1 ./run-all.sh to skip pauses.
#   Discover 01-03 · Protect 04-07 · Enforce 08 · Trust 09-10 · Operate 11-12 · Under the hood 13
cd "$(dirname "$0")" || exit 1
for s in 01-inventory.sh 02-endpoint-scan.sh 03-client-telemetry.sh \
         04-tls.sh 05-ssh.sh 06-container-app.sh 07-pq-front-door.sh \
         08-fleet-policy.sh 09-pq-pki.sh 10-signing.sh 12-performance.sh 13-ml-kem.sh; do
  ./"$s"
done
echo; echo "Optional: sudo -E ./11-wire-capture.sh   (packet-level view, needs tcpdump + wireshark-cli)"
