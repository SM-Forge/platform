# ADR 0012 — Resource budget and isolation

- **Status:** Accepted (2026-12-21)

## Context

Staging and prod share one 6 GiB VM. Many apps exist but only one is in use at
a time; a staging leak must never take down prod. Projects must not reach
each other's data.

## Decision

**Budget (`resources.size: small`, 6 GiB VM), approximate requests:**

| Component | Memory |
|---|---|
| K3s + system pods | ~600 Mi |
| ArgoCD (slim) | ~500 Mi |
| Traefik, cert-manager, Infisical operator, CNPG operator | ~350 Mi |
| `pg-staging` / `pg-prod` | 384 Mi / 512 Mi |
| Alloy | ~256 Mi |
| **Platform total** | **~2.6 Gi** |
| **Left for apps** | **~3.4 Gi** |

**Per namespace baseline** (rendered for every `<project>-<env>`):

- `LimitRange`: default request 64 Mi / 50m, default limit 256 Mi; every
  container must set memory limits (chart enforces).
- `ResourceQuota`: `limits.memory` from `resources.namespaceQuota`
  (small: staging 1 Gi, prod 1.5 Gi), plus `pods: 20`.
- **PriorityClasses:** `platform-critical` (100000), `prod` (1000),
  `staging` (100, `preemptionPolicy: Never`). Under memory pressure the kubelet
  evicts staging first.
- **Staging scaled to 0:** `replicas: ${resources.stagingDefaultReplicas}` in
  staging values; ArgoCD ignores `/spec/replicas` in staging (ADR 0003), so
  `kubectl scale --replicas=1` brings a service up and leaves it up until you
  scale it back down.
- **NetworkPolicies** (enforced by K3s' embedded network-policy controller;
  verify it is active in runbook 04):
  - default deny ingress and egress in every app namespace;
  - allow DNS to `kube-system`;
  - allow ingress from the `ingress` namespace to pods with an Ingress;
  - allow egress to `db-<same env>` on 5432 only;
  - allow egress to the internet (0.0.0.0/0 except cluster and pod CIDRs);
  - allow same-namespace traffic (services of one project/env talk freely).
- **Pod security:** namespaces labelled
  `pod-security.kubernetes.io/enforce: restricted` (baseline where a chart
  cannot comply).

## Alternatives

- **No quotas** — one runaway JVM fills the node.
- **Separate staging cluster** — not possible on one laptop; possible later
  via `cluster.environments` (ADR 0001).

## Consequences

- Java services need explicit `-XX:MaxRAMPercentage=75` and ≥ 384 Mi limits.
- Adding a project consumes quota only when its pods run; idle staging is free.
- `medium`/`large` presets scale these numbers on bigger targets.
