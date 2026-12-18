#!/usr/bin/env bash
# Shared helpers for the RHEL PQC demo scripts.
set -uo pipefail

WORKDIR="${WORKDIR:-/tmp/pqc-demo}"
OPENSSL="${OPENSSL:-openssl}"
TLS_PORT="${TLS_PORT:-4433}"
mkdir -p "$WORKDIR"

B=$'\e[1m'; G=$'\e[32m'; Y=$'\e[33m'; R=$'\e[31m'; C=$'\e[36m'; N=$'\e[0m'

banner() { echo; echo "${B}${C}==================== $* ====================${N}"; }
say()    { echo "${Y}# $*${N}"; }
ok()     { echo "${G}✔ $*${N}"; }
warn()   { echo "${R}✘ $*${N}"; }

# Print a command, then run it. Pass the command as ONE quoted string so
# pipes/redirections are shown exactly as executed.
run() {
  echo "${B}\$ $*${N}"
  eval "$@"
}

pause() {
  [[ "${DEMO_AUTO:-0}" == 1 ]] && return 0
  read -rp "${C}[press Enter to continue]${N} " _
}

need() {
  for c in "$@"; do
    command -v "$c" >/dev/null 2>&1 || { warn "missing command: $c"; return 1; }
  done
}

# Wait until something is listening on localhost:$1
wait_port() {
  for _ in $(seq 1 50); do
    (exec 3<>"/dev/tcp/127.0.0.1/$1") 2>/dev/null && return 0
    sleep 0.1
  done
  return 1
}

# ── Shared demo infrastructure (used by several use cases) ──
KITDIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
APP_PORT="${APP_PORT:-10443}"
# Simulated fleet: name:host-port:policy (legacy01 runs NO-PQ to stand in for an older server)
FLEET_HOSTS=("web01:4501:" "api01:4502:" "legacy01:4503:DEFAULT:NO-PQ")

ensure_fleet() {  # build and start the simulated fleet if it is not running
  podman image exists localhost/pqc-fleet-host || podman build -q -t localhost/pqc-fleet-host "$KITDIR/fleet" >/dev/null || return 1
  local h name port policy
  for h in "${FLEET_HOSTS[@]}"; do
    name=${h%%:*}; port=${h#*:}; policy=${port#*:}; port=${port%%:*}
    podman container exists "pqc-$name" && continue
    podman run -d --name "pqc-$name" --hostname "$name" -p "$port:4433" -e POLICY="$policy" \
      localhost/pqc-fleet-host >/dev/null || return 1
  done
  for h in "${FLEET_HOSTS[@]}"; do port=${h#*:}; wait_tls "${port%%:*}"; done
}

# Wait until a TLS handshake succeeds on localhost:$1 (podman accepts TCP before the service is ready)
wait_tls() {
  for _ in $(seq 1 60); do
    $OPENSSL s_client -connect "localhost:$1" -brief </dev/null 2>&1 | grep -q "^Protocol version" && return 0
    sleep 0.5
  done
  return 1
}

ensure_app() {  # build (cached) and start the Quantum-Safe Check app; recreate it if the image changed
  podman build -q -t localhost/pqc-app "$KITDIR/app" >/dev/null || return 1
  if podman container exists pqc-app && \
     [[ "$(podman inspect -f '{{.Image}}' pqc-app)" != "$(podman image inspect -f '{{.Id}}' localhost/pqc-app)" ]]; then
    podman rm -f -t 1 pqc-app >/dev/null
  fi
  if ! podman container exists pqc-app; then
    podman run -d --name pqc-app -p "$APP_PORT:8443" localhost/pqc-app >/dev/null || return 1
    wait_tls "$APP_PORT"
  fi
}
