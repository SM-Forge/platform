# ADR 0016 — Infisical isolation with an admission policy

- **Status:** Accepted (2026-12-21). Amends ADR 0007.

## Context

ADR 0007 uses one machine identity per cluster that can read every Infisical
project, behind one cluster-wide `InfisicalAuth`. The operator lets any
namespace use that auth (`namespaceIsolation: false`) and does not restrict
its v1alpha1 kinds at all. Every `-cd` repo can ship `extraManifests`
(rule 15), so a service could sync **another project's** secrets, or write a
Secret into another namespace. That breaks ADR 0012 (projects never reach
each other's data).

## Decision

Keep one identity per cluster, and enforce the scope with a native
**ValidatingAdmissionPolicy** (`infisical-project-isolation`, root chart).
It applies to every namespace labelled `platform/project` (the app
namespaces from `project-baseline`) and denies:

- any `secrets.infisical.com` kind except `InfisicalStaticSecret`;
- an `InfisicalStaticSecret` whose sources are not the namespace's own
  Infisical project (`platform/infisical-project-id` label, from
  `project.yaml`) and environment (`platform/env`), or that use
  `projectSlug`;
- one whose `infisicalAuthRef` is not `infisical/cluster`;
- one whose targets are in another namespace.

Platform namespaces (`cert-manager`, `observability`, `infisical`) have no
`platform/project` label and use the same auth for the `platform` project.
Services cannot change Namespace labels (their AppProject allows no
cluster-scoped objects).

## Per target

Same on every target: ValidatingAdmissionPolicy is GA since Kubernetes 1.30.

## Alternatives

- **One machine identity per project, `namespaceIsolation: true`** —
  strongest, but a new identity and a hand-made Secret per project namespace.
- **Accept the risk** — the repos are public and the owner may add
  contributors later.

## Consequences

- `project.yaml` must carry `infisicalProjectId`; the baseline chart fails
  without it.
- A new Infisical kind in a later operator version is denied in app
  namespaces until this policy allows it.
