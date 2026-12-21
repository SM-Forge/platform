# ADR 0001 — Portable core and one profile per cluster

- **Status:** Accepted (2026-12-21)

## Context

The first target is a MacBook Air M1 running K3s in a Colima VM. Later targets
may be a Linux VPS or AWS EKS, possibly with staging and prod on different
clusters. We want to change targets without rewriting service repos, CI or
conventions.

## Decision

Split the platform in two layers.

**Core (target-agnostic):** naming and conventions, the shared app Helm chart,
`-cd` repos, CI/CD workflows, ArgoCD app-of-apps structure, Infisical layout,
namespace baseline (quotas, limits, priority classes, network policies),
observability pipeline, rulebook. The core never mentions Colima, Netbird, a
storage class, an ingress class or a domain literally — it reads them from the
profile.

**Cluster profile:** `clusters/<cluster>/profile.yaml` holds every setting that
depends on the target (schema: `assets/intake/profile.schema.json`, questions:
`assets/intake/questions.yaml`).

Mechanics:

1. **Each cluster runs its own ArgoCD** (private clusters cannot be reached
   from a central one). Its root Application renders the Helm chart
   `gitops/root` with the cluster's `profile.yaml` as values file. The chart
   emits one Application per platform component where
   `components.<x>.enabled: true`, with values derived from the profile
   (`.Values.ingress.controller`, `.Values.storage.class`, …).
2. Services are generated per *(service × environment hosted by the cluster)*
   by an ApplicationSet rendered by the same chart.
   `cluster.environments` decides which environments a cluster hosts, so
   moving prod to another cluster = edit two profiles, nothing else.
3. Target-specific choices are enums with a default, never free-form code:
   `postgres.mode: cnpg|external`, `ingress.controller`, `ingress.exposure`,
   `dns.records.provider`, `tls.dns01.provider`, `access.mode`.
4. Only runbook step 02 (host provisioning) has one page per target. Every
   other step is shared, with short "On target X" notes.
5. The app chart consumes only generic values (`ingress.className`,
   `ingress.host`, `database.host`…). Services never know the target.

## Per target

| Setting | colima-macos (M1) | linux-k3s (VPS) | eks |
|---|---|---|---|
| Provisioning | Colima + K3s | K3s install script | eksctl/Terraform (untested) |
| Ingress | Traefik, hostPort | Traefik, hostPort | AWS LB Controller |
| Storage | local-path | local-path | gp3 |
| Postgres | cnpg | cnpg | external (RDS) or cnpg |
| Access | Netbird | Netbird | public LB or Netbird routing peer |
| Records / DNS-01 | Netbird zone / Porkbun or Route 53 | same | Route 53 |

## Alternatives

- **Fork the docs per target** — drifts immediately.
- **Terraform/Crossplane for everything** — heavy for a single-node homelab;
  can be added for EKS later without changing the core.

## Consequences

- Adding a target = new runbook `02x` page + enum values + per-target notes.
- Org-level keys (`org`, `sonar`, `infisical`, `ci`) are repeated in every
  profile; the agent must check they are identical across profiles.
- The EKS column stays design-level until someone runs it.
