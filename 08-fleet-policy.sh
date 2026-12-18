#!/usr/bin/env bash
# Use case 8: enforce post-quantum key exchange across a fleet with Ansible.
# A custom crypto-policies subpolicy (fleet/PQ-ONLY.pmod) is rolled out with the
# rhel-system-roles.crypto_policies role to the "internet_facing" inventory group.
# The fleet is simulated with UBI 10 containers (podman connection); for real
# servers the same playbook runs over SSH.
# Needs: ansible-core + rhel-system-roles (RHEL AppStream), and for the simulated
# fleet only: ansible-collection-containers-podman (EPEL).
source "$(dirname "$0")/lib.sh"
need ansible-playbook podman || { say "sudo dnf install ansible-core rhel-system-roles"; exit 1; }
[[ -d /usr/share/ansible/roles/rhel-system-roles.crypto_policies ]] || { warn "missing rhel-system-roles (sudo dnf install rhel-system-roles)"; exit 1; }
ansible-doc -t connection containers.podman.podman >/dev/null 2>&1 || { warn "missing containers.podman collection (EPEL: sudo dnf install ansible-collection-containers-podman)"; exit 1; }
F="$KITDIR/fleet"
export ANSIBLE_STDOUT_CALLBACK=default ANSIBLE_DISPLAY_SKIPPED_HOSTS=false ANSIBLE_DISPLAY_OK_HOSTS=false
export ANSIBLE_NOCOLOR=1

fleet_status() {
  printf "${B}%-10s %-17s %-16s %-24s %s${N}\n" HOST GROUP POLICY "DEFAULT CLIENT" "CLASSICAL CLIENT"
  local h name port grp pol def leg
  for h in "${FLEET_HOSTS[@]}"; do
    name=${h%%:*}; port=${h#*:}; port=${port%%:*}
    grp=internal; [[ $name != legacy01 ]] && grp=internet_facing
    pol=$(podman exec "pqc-$name" update-crypto-policies --show)
    wait_tls "$port"
    def=$($OPENSSL s_client -connect "localhost:$port" -brief </dev/null 2>&1 | sed -nE 's/.*(group|Temp Key): ([^,]*).*/\2/p')
    if $OPENSSL s_client -connect "localhost:$port" -brief -groups X25519:secp256r1 </dev/null 2>&1 | grep -q "^Protocol version"; then
      leg="${R}accepted${N}"; else leg="${G}refused${N}"; fi
    printf "%-10s %-17s %-16s %-24s %b\n" "$name" "$grp" "$pol" "$def" "$leg"
  done
}

banner "8. Enforce: post-quantum policy across the fleet with Ansible"
ensure_fleet || { warn "could not start the simulated fleet"; exit 1; }
podman exec pqc-web01 update-crypto-policies --show | grep -q PQ-ONLY && \
  ansible-playbook -i "$F/inventory.ini" "$F/revert.yml" >/dev/null   # start from a clean DEFAULT state

say "The fleet today (inventory groups from fleet/inventory.ini)"
fleet_status
pause

say "The custom subpolicy: remove classical groups, keep only hybrid ML-KEM key exchange"
run "grep -v '^#' $F/PQ-ONLY.pmod | grep ."
say "The playbook: ship the subpolicy, apply it with the RHEL System Role, restart the service"
run "cat $F/pq-only.yml"
pause

say "Roll it out to the internet_facing group"
run "ansible-playbook -i $F/inventory.ini $F/pq-only.yml | grep -E '^(PLAY|TASK|changed|fatal)|ok=' "
pause

say "The fleet after enforcement"
fleet_status
say "The same subpolicy restricts SSH too:"
run "podman exec pqc-web01 grep KexAlgorithms /etc/crypto-policies/back-ends/opensshserver.config"
say "Careful: admin clients without ML-KEM (OpenSSH older than 9.9) can no longer connect. Keep a break-glass path."
pause

say "Rollback is the same role with crypto_policies_policy: DEFAULT"
run "ansible-playbook -i $F/inventory.ini $F/revert.yml | grep -E 'ok='"
ok "Fleet demo done (containers stay up for use case 2: podman rm -f pqc-web01 pqc-api01 pqc-legacy01 to remove)"
