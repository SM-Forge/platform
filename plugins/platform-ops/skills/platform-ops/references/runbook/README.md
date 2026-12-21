# Runbook — build a cluster from zero

Run the steps **in order**, after the intake (SKILL.md §1). Only step 02
depends on the target: run `02a`, `02b` or `02c` according to
`cluster.target`.

| Step | Page | Targets |
|---|---|---|
| 00 | [Prerequisites and accounts](00-prerequisites.md) | all |
| 01 | [Prepare the host machine](01-prepare-host.md) | colima-macos, linux-k3s |
| 02a | [Provision: Colima + K3s on macOS](02a-provision-colima.md) | colima-macos |
| 02b | [Provision: K3s on Linux](02b-provision-linux-k3s.md) | linux-k3s |
| 02c | [Provision: EKS (untested)](02c-provision-eks.md) | eks |
| 03 | [Netbird](03-netbird.md) | when `access.netbird.enabled` |
| 04 | [ArgoCD bootstrap + project baseline](04-argocd-bootstrap.md) | all |
| 05 | [Infisical operator](05-infisical.md) | all |
| 06 | [Ingress, DNS and TLS](06-ingress-dns-tls.md) | all |
| 07 | [PostgreSQL](07-postgres.md) | all |
| 08 | [Observability and alerting](08-observability.md) | when `observability.enabled` |
| 09 | [GitHub org, CI/CD and SonarCloud](09-github-org-and-ci.md) | once per org |
| 10 | [Shared app chart and repo templates](10-app-chart-and-templates.md) | once per org |
| 11 | [Smoke test: first service, staging → prod](11-smoke-test.md) | all |

Steps 09 and 10 are org-wide: on a second cluster, only verify them.

## Step format

Every step has:

- **Inputs** — profile keys it reads (`${cluster.name}` = value from the profile).
- **Do** — commands / files. Idempotent: check before changing.
- **Verify** — commands and the expected result. Stop if it fails.
- **Undo** — how to revert the step.
- **On target X** — differences per target, when any.

From step 04 on, *everything* that lands in the cluster is a file committed to
the `platform` repo and applied by ArgoCD. `kubectl apply` by hand is only
used in step 04 (bootstrap) and step 05 (the one bootstrap secret).

## Conventions in commands

- `PROFILE=clusters/${cluster.name}/profile.yaml`
- `yq` reads the profile: `yq '.dns.baseDomain' "$PROFILE"`.
- Tools on the admin laptop: `kubectl`, `helm`, `yq`, `gh`, `infisical` CLI,
  `jq`. Versions are not critical; install with Homebrew.
- Secret values are read straight from Infisical into the target command
  (`infisical secrets get … --plain | …`), never printed or pasted in chat.
