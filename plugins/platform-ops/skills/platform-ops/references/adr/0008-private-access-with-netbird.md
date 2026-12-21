# ADR 0008 — Private access through Netbird

- **Status:** Accepted (2026-12-21)

## Context

The user already runs a Netbird Cloud network for a homelab. Apps are for a
single user; nothing needs to be on the public internet.

## Decision

- `access.mode: private`. No port is opened on any router; no public
  ingress.
- **Netbird runs inside the cluster host** (the Colima VM on the M1, the
  server itself on a VPS) as a peer in group `access.netbird.peerGroup`
  (e.g. `platform-m1`). Enrolled with a reusable setup key stored at
  `access.netbird.setupKeyRef`; the peer is renamed to a stable name
  (used in `cluster.apiServerName`).
- On the M1, the macOS host may also be a Netbird peer (for SSH to the Mac),
  in the same group.
- **Access policy (Netbird dashboard):** only `access.netbird.allowedGroups`
  (your devices) → `platform-<cluster>` on TCP 443 (ingress), 6443
  (Kubernetes API) and 22 (SSH). No policy from `platform-<cluster>` to the
  homelab groups, so a compromised cluster cannot reach the homelab.
- **Ingress exposure (`ingress.exposure: hostPort`):** Traefik binds 80/443 on
  the node, so it is reachable on the node's Netbird address.
- **Kubernetes API:** K3s gets `--tls-san ${cluster.apiServerName}`;
  the kubeconfig on your laptop uses that name.

## Per target

- **linux-k3s:** same; additionally the host firewall (ufw) allows 80/443/6443
  only on the Netbird interface `wt0`.
- **eks:** `access.mode: public` with an AWS load balancer, or a Netbird
  routing peer pod for private access — decide when implementing.

## Alternatives

- **Netbird on macOS only + Colima port forwarding** — Colima forwards to
  `127.0.0.1` by default, extra forwarding glue required.
- **Cloudflare Tunnel / public exposure** — not needed for a single user.

## Consequences

- Recreating the VM requires re-enrolling Netbird (runbook 03, idempotent).
- Anything outside your Netbird network (e.g. GitHub webhooks, uptime
  checkers) cannot reach the apps; ArgoCD polls Git instead of webhooks.
