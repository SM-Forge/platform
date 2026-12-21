# ADR 0003 — GitOps with ArgoCD

- **Status:** Accepted (2026-12-21)

## Context

The CityPulse VPS deploys by SSH + docker compose from GitHub Actions. On
Kubernetes we want the cluster to pull its desired state from Git, so that CI
never needs credentials to the cluster and the cluster can be rebuilt from Git.

## Decision

- **ArgoCD** is the only thing that changes the cluster after bootstrap.
- **One ArgoCD per cluster**, managing only its own cluster (`in-cluster`).
- **App-of-apps:** one root Application per cluster,
  `gitops/bootstrap/root-<cluster>.yaml`, renders the Helm chart
  `gitops/root` with `valueFiles: [../../clusters/<cluster>/profile.yaml]`.
  The chart emits (ADR 0001):
  - `platform-<component>` Applications, one per enabled component, values
    computed from the profile (upstream chart + `gitops/platform/<component>/values.yaml`
    + optional `clusters/<cluster>/values/<component>.yaml`);
  - `argocd` itself (ArgoCD manages its own upgrades after bootstrap);
  - ApplicationSet `projects`: Git files generator over
    `gitops/projects/*/project.yaml` → AppProject + namespaces + baseline
    (rendered by `gitops/project-baseline`, a small local chart);
  - ApplicationSet `services`: matrix of Git files
    `gitops/projects/*/services/*.yaml` × list generator of
    `cluster.environments` → one Application named `<service>-<env>` in
    namespace `<project>-<env>`, skipped when the service file excludes
    that environment.
- **Service Applications use multi-source:** the app chart from
  `oci://ghcr.io/<org>/charts` (version pinned in the service registration
  file) + values from the `<service>-cd` repo (`$values/values/<env>.yaml`).
- **One AppProject per project**: source repos restricted to
  `https://github.com/<org>/*` and the GHCR chart; destinations restricted to
  `<project>-staging` / `<project>-prod`; no cluster-scoped resources.
- **Sync policy:** automated, prune, self-heal for everything **except** the
  `replicas` field of staging Deployments (`ignoreDifferences` on
  `/spec/replicas` + `RespectIgnoreDifferences=true`), so `kubectl scale` works
  for staging (ADR 0012).
- **Slim install (`resources.size: small`):** Dex and the notifications
  controller disabled; single replica of everything; ApplicationSet controller
  kept. UI reachable only through the private ingress (`argocd.<baseDomain>`),
  local `admin` account, password rotated after bootstrap and stored in your
  password manager.

## Alternatives

- **Flux** — equally valid; ArgoCD chosen for its UI (useful as single user)
  and because it was already in use.
- **Argo CD Image Updater** — not needed: CI writes the digest into the `-cd`
  repo, which keeps the audit trail in Git.

## Consequences

- Rollback = `git revert` in the `-cd` repo.
- Manual `kubectl` changes are reverted by self-heal (except staging replicas).
- ArgoCD needs read access to public repos only (no repo credentials) as long
  as repos and GHCR charts are public (ADR 0013).
