# ADR 0009 — DNS names and TLS certificates

- **Status:** Accepted. m1: `tls.dns01.provider: porkbun-webhook` (octabits-io webhook, 2026-12-22); no ACME e-mail (runbook 06)

## Context

`mustapha.fyi` is registered at Porkbun and already used by the homelab. The
apps are private (ADR 0008) but should have real HTTPS certificates. No IP
address may appear in a public repo.

## Decision

- **One sub-domain per cluster:** `dns.baseDomain` = `s.mustapha.fyi` for the
  M1. Hostnames:
  - prod: `<service>.<project>.s.mustapha.fyi`
  - staging: `<service>.<project>.stg.s.mustapha.fyi`
  - platform: `argocd.s.mustapha.fyi`
- **Records (`dns.records.provider: netbird-zone`):** a Netbird **custom DNS
  zone** `s.mustapha.fyi`, distributed to `access.netbird.allowedGroups`,
  resolves app names to the cluster peer's Netbird address. Nothing is
  published in public DNS. Verify whether the zone accepts a wildcard record;
  if not, the `services` ApplicationSet adds one record per hostname through
  the Netbird API (a small Job), or fall back to `porkbun` (public A record to
  the Netbird `100.x` address, unreachable outside Netbird).
- **Certificates:** cert-manager, `ClusterIssuer` `letsencrypt` (+
  `letsencrypt-staging` for tests), **DNS-01** challenge (HTTP-01 is impossible
  for private hosts). One certificate per Ingress host.
- **DNS-01 provider (open):**
  - `porkbun-webhook` — free; uses a community webhook (no official one;
    candidates are small, rarely updated projects). Pin by digest, run
    cert-manager's DNS-01 conformance tests, accept the maintenance risk.
  - `route53` — delegate `s.mustapha.fyi` to a Route 53 hosted zone with NS
    records at Porkbun (~0.50 USD/month). Native cert-manager solver, and the
    same setup works on EKS. **Recommended.**
  - `acme-dns` / `cloudflare` — supported by cert-manager natively but need an
    extra service or moving the zone.
- ACME e-mail is a reference (`tls.acmeEmailRef`), never written in Git.

## Alternatives

- **Internal CA / self-signed** — browser warnings on every device.
- **Wildcard certificates per project** — fewer issuances but needs DNS-01
  anyway; per-host is simpler with cert-manager and well within rate limits.

## Consequences

- Porkbun API access (or Route 53 credentials) is a platform secret.
- Netbird DNS must be active on every client device for names to resolve.
