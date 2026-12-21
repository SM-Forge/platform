# ADR 0013 — Public repositories and what may be committed

- **Status:** Accepted (2026-12-21)

## Context

SonarCloud's free tier and GitHub's free arm64 runners target public repos.
The user accepts public repos as long as no sensitive information leaks,
IP addresses included.

## Decision

All org repos are **public**, and GHCR packages are **public** (so the cluster
pulls without credentials). Therefore:

**Never committed:** secrets, tokens, keys, kubeconfigs, IP addresses (public
or Netbird), e-mail addresses, Netbird setup keys, personal machine hostnames,
Infisical client ids, rendered Kubernetes Secrets, `.env` files.

**Allowed:** platform DNS names under `dns.baseDomain`, Netbird group names,
references (`infisical:/…`, `manual:…`), image digests, chart versions.

**Enforcement:**

- GitHub **secret scanning + push protection** enabled org-wide.
- A shared pre-commit/CI check (`gitleaks`) in `deployment-workflows` runs on
  every PR.
- Workflows never `echo` secrets; values read at runtime are masked with
  `::add-mask::`; `set -x` is forbidden in steps that touch secrets.
- Workflow logs of public repos are public: CI prints no internal hostnames
  besides platform DNS names.

## Consequences

- Fork PRs cannot access secrets (GitHub default) — Sonar analysis of fork PRs
  is skipped; fine for a single maintainer.
- If a project ever needs to be private, its CI must move to paid/limited
  runner minutes and Sonar's paid plan; note it in a new ADR.
