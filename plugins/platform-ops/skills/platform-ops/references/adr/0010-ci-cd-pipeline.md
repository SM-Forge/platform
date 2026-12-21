# ADR 0010 — CI/CD: reusable workflows, multi-arch images, digest promotion

- **Status:** Accepted (2026-12-21)

## Context

The CityPulse org has a working pattern: service repos call reusable workflows
in `deployment-workflows`; a release tag promotes an immutable digest to the
service's `-cd` repo through a GitHub App dispatch. We reproduce it in the new
org, replacing the SSH deploy with GitOps.

## Decision

**Repos:** `deployment-workflows` holds reusable workflows and composite
actions; every service repo has three thin callers:

| Caller | Trigger | Calls | Does |
|---|---|---|---|
| `pr.yml` | pull_request | `ci-pr-<lang>.yml` | lint, unit tests, coverage, SonarCloud PR analysis, image build without push |
| `main.yml` | push to main | `ci-main-<lang>.yml` | tests, SonarCloud, build + push `sha-<short>` image, output digest |
| `release.yml` | tag `v*.*.*` | `ci-release.yml` | check tag is on main, re-tag the existing digest as `vX.Y.Z` (no rebuild), dispatch `promote.yml` in `<service>-cd` with `environment: staging` |

With `ci.stagingTrigger: main`, `main.yml` dispatches to staging instead.

**Multi-arch builds:** for each entry of `ci.platforms`, a matrix job builds on
a **native runner** (`ubuntu-24.04-arm` for arm64, `ubuntu-24.04` for amd64)
and pushes by digest; a merge job creates the **multi-arch index** with
`docker buildx imagetools create` and outputs its digest. That index digest is
the only thing promoted. Arm64 hosted runners are free on public repos.

**Promotion (`<service>-cd/.github/workflows/promote.yml`):**

- `workflow_dispatch` inputs: `environment`, and for staging `image_digest`,
  `image_tag`, `source_commit`.
- `environment: ${{ inputs.environment }}` → the GitHub Environment `prod` has
  **required reviewers** = `org.prodReviewers`. Staging has none.
- Staging: writes the given digest to `values/staging.yaml`.
- Prod: **takes no digest input** — it copies the digest currently in
  `values/staging.yaml` to `values/prod.yaml`. Only what ran in staging can
  reach prod.
- Commits with the GitHub App identity (`org.automationApp.name`); ArgoCD
  syncs within its poll interval.
- Validates the digest format (`^sha256:[a-f0-9]{64}$`); `concurrency` group
  per environment.

**Quality gates:** SonarCloud quality gate required on PRs (free for public
projects); branch ruleset on `main` requires the PR checks; tag ruleset
restricts `v*` tags to maintainers.

**Pinning and updates:** all third-party actions pinned by commit SHA;
reusable workflows referenced by tag (`@v1`); **Renovate** (Mend app,
shared preset in `renovate-config`) bumps actions, base images, chart
versions.

## Alternatives

- **QEMU emulation for arm64** — slow (Java especially); native runners are free.
- **Deploy on every main push to prod** — no human gate; rejected.
- **ArgoCD Image Updater** — loses the explicit Git audit trail.

## Consequences

- No cluster credentials in GitHub at all.
- Rollback = revert the digest commit in the `-cd` repo (or re-run promote
  with an older digest for staging).
- Two builds per release on two runners; acceptable on free public runners.
