# Post-Quantum Cryptography on RHEL 10 — Migration Demo Kit

**Site:** https://kubealex.github.io/rhel-pqc/

Scripted demos that walk through a post-quantum cryptography (PQC) migration on RHEL 10.x:
**discover** what is exposed, **protect** it, **enforce** policy across the fleet, then migrate
**trust** (PKI, signing) and **operate** safely. Built for a mixed audience of security leaders and
technical teams. Uses tools that ship with the OS (OpenSSL 3.5+, OpenSSH, crypto-policies,
nginx, Podman, Ansible System Roles).

## Prerequisites

One RHEL 10.1+ host (tested on 10.3) with sudo, and access to `registry.access.redhat.com`.

```bash
sudo dnf install -y openssl openssh-clients openssh-server curl vim-common python3 podman \
                    ansible-core rhel-system-roles
sudo systemctl enable --now sshd
sudo dnf install -y ansible-collection-containers-podman   # EPEL, only for the simulated fleet (use case 8)
sudo dnf install -y gnutls-utils tcpdump wireshark-cli      # optional (use cases 1 and 11)
```

Ports used: 4433 (test TLS server), 10443 (app), 11443 (front door), 4501–4503 (simulated fleet).

## Quick start

```bash
./run-all.sh                 # interactive: press Enter between steps
DEMO_AUTO=1 ./run-all.sh     # no pauses (rehearsal)
sudo -E ./11-wire-capture.sh # packet-level view, needs root
```

Each script stands alone. Files go to `/tmp/pqc-demo` (`WORKDIR=`). Other settings: `TLS_PORT`,
`APP_PORT`, `FRONT_PORT`, `SSH_TARGET`, `TARGETS` (scanner list), `SPEED_SECS`.

## Use cases

| Phase | # | Script | What it shows | Why it matters |
|---|---|---|---|---|
| Discover | 1 | `01-inventory.sh` | PQC algorithms and hybrid groups enabled by the DEFAULT crypto policy | PQC is already on, so the work is finding exceptions |
| | 2 | `02-endpoint-scan.sh` | TLS/SSH endpoints classified as PQ enforced / PQ ready / classical, CSV report | What is still exposed, as a number |
| | 3 | `03-client-telemetry.sh` | nginx logs the key exchange per request, summarized as a % quantum-safe metric | A KPI, and the systems holding it back |
| Protect | 4 | `04-tls.sh` | TLS 1.3 with X25519MLKEM768 + ML-DSA cert; legacy client; enforcing; curl | Web/API traffic protected, no flag day |
| | 5 | `05-ssh.sh` | `mlkem768x25519-sha256` negotiated by default | Admin access already protected |
| | 6 | `06-container-app.sh` + `app/` | "Quantum-Safe Check" app on UBI 10, dual certificates, `PQC_ONLY=1` | Containers inherit PQC, no code |
| | 7 | `07-pq-front-door.sh` + `frontdoor/` | TLS 1.2 legacy app behind an nginx proxy that accepts only hybrid ML-KEM | Legacy apps protected, unchanged |
| Enforce | 8 | `08-fleet-policy.sh` + `fleet/` | Custom `PQ-ONLY` subpolicy rolled out with `rhel-system-roles.crypto_policies`, then rolled back | Enforcement as code, by risk tier |
| Trust | 9 | `09-pq-pki.sh` | ML-DSA-87 root CA issues an ML-DSA-65 server certificate | PKI migration can be tested now |
| | 10 | `10-signing.sh` | ML-DSA sign/verify, tamper detection, size table | Quantum-safe supply-chain signing |
| Operate | 11 | `11-wire-capture.sh` *(root)* | Hybrid vs classical ClientHello size with tcpdump/tshark | Test middleboxes before enforcing |
| | 12 | `12-performance.sh` | `openssl speed` PQ vs classical | No hardware refresh; plan for bandwidth |
| Under the hood | 13 | `13-ml-kem.sh` | ML-KEM-768 encapsulate/decapsulate | Background for technical audiences |

The simulated fleet (`web01`, `api01`, `legacy01`) is three UBI 10 containers built from `fleet/`.
`legacy01` runs the built-in `NO-PQ` subpolicy to stand in for an older server. Use cases 2 and 8
share it. For real servers, put your hosts in `scan-targets.txt` and `fleet/inventory.ini`, and
drop the `ansible_connection` line.

## Web page

`docs/index.html` is the published site (GitHub Pages from `/docs`): a static PatternFly 6 page (HTML, CSS and
vanilla JS from the CDN, no build step) with light and dark themes, a sidebar (Overview, Prerequisites, Use cases
grouped by phase, Reference) and deep links such as `#/uc/7`. The overview recaps why, what and how, groups the
benefits, and summarizes all use cases.

`docs/classic.html` is the content source, a plain single-page version of the same material. **Don't edit
`index.html` by hand**: edit `classic.html`, then run `python3 docs/gen-patternfly.py`. `docs/patternfly.html`
only redirects old links to `index.html`.

## Suggested talk track (~30 min)

1. **Why now** (exec summary): harvest-now-decrypt-later, final NIST standards, CNSA 2.0 / EU timelines.
2. **Discover** → 1, 2, 3. "PQC is on. Here is what is still classical, and here is our percentage."
3. **Protect** → 4, 5, 6 (put the app URL on screen), 7. Hybrid by default, and a front door for what can't change.
4. **Enforce** → 8. One playbook, scoped by risk, reversible. Mention the SSH lockout caveat.
5. **Trust and operate** → 9–12. PKI and signing are next. Middleboxes are the real risk, not CPU.
6. **Checklist**: inventory, prioritize, protect, test middleboxes, enforce by tier, plan PKI.

## Notes and caveats

- Written for RHEL 10.1+. On RHEL 10.0, PQC was a Technology Preview (`oqsprovider` + `DEFAULT:TEST-PQ`).
- Results were captured in non-FIPS mode. Check the RHEL 10.3 release notes for algorithms allowed in FIPS mode.
- The DEFAULT policy offers only *hybrid* groups. Pure ML-KEM-768 works when both ends ask for it.
- `PQ-ONLY` also restricts SSH to ML-KEM key exchange: clients older than OpenSSH 9.9 are refused.
- Apps that bundle their own TLS stack don't follow crypto-policies. Telemetry (use case 3) finds them.
- SSH host/user keys and most web certificates are still classical. Only the key exchange is PQ.
- Demo keys for the front door are world-readable so rootless nginx can read them. Demo only.
- Cleanup: `podman rm -f pqc-app pqc-web01 pqc-api01 pqc-legacy01 pqc-front-door pqc-legacy-app; podman network rm pqc-net`
- Run the whole kit once on the demo machine first (`DEMO_AUTO=1 ./run-all.sh`).
