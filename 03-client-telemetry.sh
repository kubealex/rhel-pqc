#!/usr/bin/env bash
# Use case 3: "Which of our CLIENTS are still classical?"
# Servers can measure this today: nginx logs the negotiated key exchange of every
# request (log_format in app/nginx-pqc.conf). Here a mix of clients hits the
# Quantum-Safe Check app, then the log is summarized into a migration metric.
source "$(dirname "$0")/lib.sh"
need podman curl python3 || exit 1
URL="https://localhost:$APP_PORT"
LOG=/opt/app-root/pqc/tls-access.log

banner "3. Discover: measure which clients are still classical"
say "One extra log_format line in nginx records the key exchange of every request"
run "grep -E 'log_format|access_log' $KITDIR/app/nginx-pqc.conf"
ensure_app || { warn "could not start the app container"; exit 1; }
podman exec pqc-app sh -c ": > $LOG"   # fresh log for the demo
pause

say "Simulate a day of traffic from different clients"
for i in 1 2 3; do curl -sk -o /dev/null "$URL/"; done
echo "  3 x curl on RHEL 10                (system OpenSSL)"
for i in 1 2; do python3 -c "import ssl,urllib.request as u; c=ssl.create_default_context(); c.check_hostname=False; c.verify_mode=ssl.CERT_NONE; u.urlopen('$URL/', context=c).read()"; done
echo "  2 x Python 3 urllib app             (system OpenSSL)"
podman run --rm --network host registry.access.redhat.com/ubi10/ubi curl -sk -o /dev/null "$URL/"
echo "  1 x curl in a UBI 10 container"
for i in 1 2; do curl -sk -o /dev/null --curves X25519 -A "PartnerGateway/4.2 (simulated legacy TLS stack)" "$URL/"; done
echo "  2 x partner integration            (simulated: classical X25519 only)"
curl -sk -o /dev/null --curves P-256 -A "MonitoringAgent/1.9 (simulated legacy TLS stack)" "$URL/"
echo "  1 x monitoring agent               (simulated: classical P-256 only)"
pause

say "Raw log lines: time | client | key exchange | protocol | user agent"
run "podman exec pqc-app tail -4 $LOG"
pause

say "Summary: share of requests protected by post-quantum key exchange"
podman exec pqc-app cat "$LOG" | awk -F'|' -v G="$G" -v R="$R" -v B="$B" -v N="$N" '
  { n++; g[$3]++; if ($3 ~ /MLKEM/) pq++; else bad[$5]++ }
  END {
    for (k in g) printf "  %-20s %3d requests\n", k, g[k]
    printf "\n  %s%sPost-quantum: %d%%%s of %d requests   %s%sClassical: %d%%%s\n", B, G, pq*100/n, N, n, B, R, (n-pq)*100/n, N
    print "\n  Classical clients to follow up:"
    for (k in bad) printf "    %s%-55s%s %d\n", R, k, N, bad[k]
  }'
echo
ok "The user agents in red are the owners to contact before enforcing PQ-only (use cases 6 and 8)."
say "In production, ship this log to your SIEM/observability stack and track the classical share over time."
