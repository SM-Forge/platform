# ADR 0007 — Secrets in Infisical, synced by its operator

- **Status:** Accepted (2026-12-21), amended by ADR 0016 (isolation)

## Context

CityPulse keeps secrets as GitHub secrets with `_PRD`/`_HPR` suffixes and
pushes rendered config to the VPS. The user has an Infisical Cloud account.
Repos are public.

## Decision

- **Infisical is the single source of truth** for app and platform secrets.
- **Layout in Infisical:**
  - One Infisical project per platform project (`<project>`), environments
    `staging` and `prod`, one folder per service: `/<service>/KEY`.
  - One Infisical project `platform` for infrastructure secrets (DNS API key,
    Netbird setup keys, Grafana Cloud token, Telegram bot, GitHub App key,
    ACME e-mail), environment `prod`.
- **In the cluster:** the **Infisical Kubernetes Operator** (namespace
  `infisical`) syncs secrets into Kubernetes Secrets. The app chart renders the
  sync resource for each service (scope: project, env, `/<service>`).
  Use the operator's current API (v1beta1 `InfisicalStaticSecret` +
  `InfisicalAuth`/connection resources; the v1alpha1 `InfisicalSecret` is
  deprecated) — *verify field names against upstream docs at install time*.
- **Authentication:** one **machine identity per cluster** (Universal Auth),
  read-only, granted to the projects the cluster hosts. Its client id/secret
  is the only bootstrap secret created by hand in the cluster
  (`infisical/universal-auth-credentials`), from the location recorded in
  `secrets.machineIdentityRef`.
- **In CI:** GitHub Actions use org-level secrets only for what CI itself
  needs (`SONAR_TOKEN`, GitHub App key). Apps' runtime secrets never go
  through CI.
- **Rotation:** change in Infisical → operator resyncs → pods restart through
  the operator's auto-reload annotation (or a chart checksum annotation).

## Alternatives

- **External Secrets Operator with the Infisical provider** — more generic,
  heavier; reconsider if a second secret backend appears.
- **SOPS/Sealed Secrets in Git** — encrypted secrets in public repos; avoided.

## Consequences

- Bootstrap list is short and documented (runbook 00, 05).
- Losing the machine identity = create a new one, update the one K8s secret.
- Infisical Cloud outage: existing secrets keep working; changes wait.
