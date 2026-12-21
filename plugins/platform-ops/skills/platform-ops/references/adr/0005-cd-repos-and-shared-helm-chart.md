# ADR 0005 — One `-cd` repo per service + a shared Helm chart

- **Status:** Accepted (2026-12-21)

## Context

The CityPulse pattern keeps one `<service>-cd` repo per service with the
desired state (image digest per environment). We keep that. Many services
across four languages need the same Kubernetes objects; a single maintainer
should not copy manifests into every repo.

## Decision

- **Shared chart `app`** in the `charts` repo, published as an OCI artifact
  to `oci://ghcr.io/<org>/charts/app` with SemVer tags. It renders:
  Deployment, Service, Ingress (optional), PodDisruptionBudget (off on single
  node), InfisicalSecret/sync resources (ADR 0007), migration Job as an ArgoCD
  `PreSync` hook (optional), ServiceAccount, probes, resource requests/limits,
  `priorityClassName` per env, security context (non-root, read-only root FS
  where possible), plus an `extraManifests` escape hatch.
- **`<service>-cd` repo** contains only values:

  ```text
  values/common.yaml     # port, probes, env vars, resources defaults
  values/staging.yaml    # image.digest, image.tag, replicas, overrides
  values/prod.yaml
  .github/workflows/promote.yml
  README.md
  ```

- **Image pinned by digest:** `image.repository: ghcr.io/<org>/<service>`,
  `image.digest: sha256:…`, `image.tag` kept for humans only.
- **Chart version** is pinned in the service registration file
  (`gitops/projects/<project>/services/<service>.yaml`, `chartVersion`).
  Renovate opens PRs to bump it.
- The chart computes hostnames from the cluster profile:
  `<service>.<project>.<baseDomain>` (prod) and
  `<service>.<project>.<stagingLabel>.<baseDomain>` (staging), overridable.

## Alternatives

- **Kustomize bases per repo** — closer to raw YAML, but duplicated manifests
  in every `-cd` repo; remote bases are awkward to version.
- **One GitOps repo per project** — fewer repos, but the user chose to keep
  the per-service `-cd` pattern.
- **Manifests inside the source repo** — mixes build and deploy history.

## Consequences

- A chart change reaches services only when their `chartVersion` is bumped —
  safe, explicit, reviewable.
- The chart needs its own CI (lint, `helm template` tests, `kubeconform`).
- Services with unusual needs use `extraManifests`, not chart forks.
