#!/usr/bin/env bash
# Use case 2: "Which of our endpoints are still classical?"
# Scans a list of TLS and SSH endpoints and classifies each one:
#   PQ enforced    hybrid ML-KEM negotiated, classical clients refused
#   PQ ready       hybrid ML-KEM negotiated, classical clients still accepted
#   CLASSICAL      no ML-KEM: traffic is exposed to harvest-now-decrypt-later
# Edit scan-targets.txt (or set TARGETS=file) to scan your own estate. Writes a CSV report.
source "$(dirname "$0")/lib.sh"
TARGETS="${TARGETS:-$KITDIR/scan-targets.txt}"
REPORT="$WORKDIR/pq-scan.csv"
CLASSICAL_GROUPS="X25519:secp256r1:secp384r1:secp521r1:X448"
CLASSICAL_KEX="curve25519-sha256,curve25519-sha256@libssh.org,ecdh-sha2-nistp256,ecdh-sha2-nistp384,ecdh-sha2-nistp521"

# TLS probe: prints "group|protocol|cert signature" for a handshake, empty on failure
tls_probe() {  # host:port [extra s_client args]
  local hp=$1; shift
  timeout 6 $OPENSSL s_client -connect "$hp" -servername "${hp%:*}" -brief "$@" </dev/null 2>&1 | awk -F': ' '
    /^Protocol version/ {p=$2} /Negotiated TLS1.3 group|Temp Key/ {g=$2; sub(/,.*/, "", g)}
    /^Signature type/ {s=$2} END {if (p) print g "|" p "|" s}'
}
# SSH probe: prints the negotiated kex, empty on failure
ssh_probe() {  # host port [extra ssh options]
  local h=$1 p=$2; shift 2
  timeout 8 ssh -v -p "$p" -o BatchMode=yes -o StrictHostKeyChecking=no -o UserKnownHostsFile=/dev/null \
    -o ConnectTimeout=5 "$@" "$h" true 2>&1 | sed -n 's/.*kex: algorithm: //p' | head -1
}

banner "2. Discover: which endpoints are still classical?"
say "Targets from $TARGETS (simulated fleet: web01, api01, legacy01 + local services + two public sites)"
ensure_fleet || { warn "could not start the simulated fleet (podman?)"; exit 1; }
ensure_app >/dev/null 2>&1 || true
pause

say "For each endpoint: 1) handshake with a default RHEL 10 client  2) handshake offering ONLY classical key exchange"
echo "endpoint,target,protocol,key_exchange,certificate,classical_accepted,status" > "$REPORT"
printf "${B}%-20s %-15s %-24s %-26s %s${N}\n" ENDPOINT PROTOCOL "KEY EXCHANGE" CERTIFICATE STATUS
total=0; pq=0
while read -r label target; do
  [[ -z "$label" || "$label" == \#* ]] && continue
  total=$((total+1))
  if [[ "$target" == ssh://* ]]; then
    hp=${target#ssh://}; h=${hp%%:*}; p=22; [[ "$hp" == *:* ]] && p=${hp##*:}
    kex=$(ssh_probe "$h" "$p"); proto="SSH"; cert="host key (classical)"
    [[ -n "$kex" ]] && classical=$(ssh_probe "$h" "$p" -o KexAlgorithms=$CLASSICAL_KEX)
  else
    r=$(tls_probe "$target"); kex=${r%%|*}; proto=$(cut -d'|' -f2 <<<"$r"); cert=$(cut -d'|' -f3 <<<"$r")
    [[ -n "$r" ]] && classical=$(tls_probe "$target" -groups "$CLASSICAL_GROUPS")
  fi
  if [[ -z "$kex" ]]; then status="unreachable"; color=$Y
  elif [[ "${kex,,}" == *mlkem* ]]; then
    pq=$((pq+1))
    if [[ -n "$classical" ]]; then status="PQ ready"; color=$G; acc=yes; else status="PQ enforced"; color="$G$B"; acc=no; fi
  else status="CLASSICAL"; color="$R$B"; acc=yes
  fi
  [[ -z "$kex" ]] && acc=""
  printf "%-20s %-15s %-24s %-26s ${color}%s${N}\n" "$label" "${proto:--}" "${kex:--}" "${cert:--}" "$status"
  echo "$label,$target,$proto,$kex,$cert,$acc,$status" >> "$REPORT"
  classical=""
done < "$TARGETS"
echo
ok "$pq of $total endpoints negotiate post-quantum key exchange. Report: $REPORT"
say "CLASSICAL rows are the migration backlog. 'PQ ready' rows are protected but still accept classical clients."
say "Certificates are still classical almost everywhere: that is the slower, PKI part of the migration (use case 9)."
